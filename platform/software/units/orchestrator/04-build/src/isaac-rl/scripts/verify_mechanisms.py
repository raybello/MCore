#!/usr/bin/env python3
"""Dynamic stroke check of the four station mechanisms in mcore_cell.usd (MCORE-270 Step 0).

Plane: [MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/) (SW-ORC)

The Phase 1 mechanism check (``verify_fk_parity.py`` section 2) sets the joint kinematically and never steps physics,
so it could not see the two Phase 1 defects found in Phase 2: the CUR-HOT lid driving into its hinge pin at the
85 deg stop (joint diverged) and the WET-BNC lid sagging under gravity. This script strokes every lid and the
WET-EXH shutter with **collisions and gravity on**, PhysX 5 TGS at 480 Hz:

  settle closed 0.5 s -> ramp open at the sourced stroke speed -> hold 1.0 s -> ramp closed -> hold 0.5 s

and measures, per mechanism: stroke reached, hold error open and closed (gravity sag), tracking error on the ramps,
and the deepest contact between the moving part and any other collider (PhysX contact reports, every step).
Pass limits and drive model: ``mcore_isaac_rl.mechanism_spec``. Writes ``benchmarks/p2b_mechanism_stroke.{json,md}``.

Usage (RBPC):
    C:\\venvs\\mcore-isaac\\Scripts\\python.exe scripts\\verify_mechanisms.py
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import sys
import time
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
PACKAGE_ROOT = SCRIPT_DIR.parent
if str(PACKAGE_ROOT) not in sys.path:
    sys.path.insert(0, str(PACKAGE_ROOT))

import numpy as np  # noqa: E402

from mcore_isaac_rl.cell_spec import load_cell_spec  # noqa: E402
from mcore_isaac_rl.mechanism_spec import (  # noqa: E402
    HOLD_TOL_MM,
    PENETRATION_REPORT_MM,
    TRACK_TOL_MM,
    evaluate_stroke,
    load_mechanism_drives,
    stroke_profile,
)

PHYSICS_DT = 1.0 / 480.0
HOLD_WINDOW = 96  # last 0.2 s of each hold


def _format_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Phase 2b Step 0 · Dynamic mechanism stroke (collisions and gravity on)",
        "",
        "- **Plane:** [MCORE-270](https://plane.raybello.com/voltpak/browse/MCORE-270/) (SW-ORC)",
        f"- **Timestamp (UTC):** `{report['timestamp_utc']}` · **Git SHA:** `{report['mcore_git_sha']}`",
        f"- **Solver:** PhysX 5 TGS, GPU dynamics, dt = 1/{round(1.0 / report['physics_dt_s'])} s",
        f"- **Overall:** **{'PASS' if report['passed'] else 'FAIL'}** "
        f"({sum(r['passed'] for r in report['results'].values())}/{len(report['results'])})",
        "",
        f"Pass: full stroke, hold error ≤ {HOLD_TOL_MM} mm open and closed, contact penetration ≤ "
        f"{PENETRATION_REPORT_MM} mm (PhysX noise floor; deeper = interpenetration), no divergence. Ramp tracking is "
        f"reported only (stroke times partly UNVERIFIED; {TRACK_TOL_MM} mm for reference). Rotary errors are at the "
        "lid tip.",
        f"Deactivated prims (diagnostic): {report['deactivated_prims'] or 'none'}",
        "",
        "| Mechanism | Stroke reached | Hold open [mm] | Hold closed [mm] | Max tracking [mm] | Max penetration [mm] "
        "(deepest contact) | Status |",
        "|---|---:|---:|---:|---:|---|---|",
    ]
    for key, r in report["results"].items():
        lines.append(
            f"| `{key}` | `{r['reached_open'] * 100:.3f} %` | `{r['hold_err_open_mm']:.4f}` | "
            f"`{r['hold_err_closed_mm']:.4f}` | `{r['max_track_err_mm']:.4f}` | `{r['max_penetration_mm']:.4f}` "
            f"({r['worst_contact'] or 'no contact'}) | **{'PASS' if r['passed'] else 'FAIL'}** |"
        )
    lines += [
        "",
        "## Drive model and sources",
        "",
        "| Mechanism | Moving mass [kg] (source) | Actuator (source) | Stroke speed (source) | Stiffness | "
        "Predicted sag [mm] |",
        "|---|---|---|---|---:|---:|",
    ]
    for key, d in report["drives"].items():
        lines.append(
            f"| `{key}` | `{d['mass_kg']}` ({d['mass_source']}) | `{d['actuator_max']} {d['actuator_unit']}` "
            f"({d['actuator_source']}) | `{d['stroke_speed']} {d['speed_unit']}` ({d['speed_source']}) | "
            f"`{d['stiffness']}` | `{d['predicted_sag_mm']}` |"
        )
    lines += [
        "",
        "Hinge: the CUR-HOT lid turns about the C10 pin, 4.0 mm outboard of the pan edge (`twin.yaml` "
        "`hinge_offset`, from `cur_params.py` `HINGE_X = LID_HALF + 4.0`). Phase 1 put the axis on the pan edge, so "
        "the pan swept through the pin and the joint diverged at the 85° stop.",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    os.environ.setdefault("CUDA_VISIBLE_DEVICES", "0")
    os.environ.setdefault("OMNI_KIT_ACCEPT_EULA", "YES")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--usd", type=Path, default=PACKAGE_ROOT / "outputs" / "usd" / "mcore_cell.usd")
    ap.add_argument("--manifest", type=Path, default=PACKAGE_ROOT / "benchmarks" / "p1_usd_manifest.json")
    ap.add_argument("--out-json", type=Path, default=PACKAGE_ROOT / "benchmarks" / "p2b_mechanism_stroke.json")
    ap.add_argument("--out-md", type=Path, default=PACKAGE_ROOT / "benchmarks" / "p2b_mechanism_stroke.md")
    ap.add_argument("--only", default="", help="comma-separated mechanism keys (default: all)")
    ap.add_argument("--trace", type=Path, default=None, help="optional JSON with per-step q/target traces")
    ap.add_argument(
        "--deactivate",
        default="",
        help="diagnostic only: comma-separated prim paths removed from the stage (e.g. a cross-unit clash under "
        "investigation); the report records them and the run is never the evidence of record",
    )
    args = ap.parse_args(argv)

    t0 = time.perf_counter()
    spec = load_cell_spec()
    manifest = json.loads(args.manifest.resolve().read_text(encoding="utf-8"))
    drives = load_mechanism_drives(spec.repo_root)
    keys = [a.key for a in spec.articulations if not args.only or a.key in args.only.split(",")]

    from isaaclab.app import AppLauncher

    sim_app = AppLauncher({"headless": True}).app
    try:
        import omni.usd
        from isaacsim.core.api import SimulationContext
        from isaacsim.core.prims import SingleArticulation
        from omni.physx import get_physx_simulation_interface
        from pxr import PhysicsSchemaTools, PhysxSchema, Usd, UsdPhysics

        usd_ctx = omni.usd.get_context()
        results: dict[str, Any] = {}
        traces: dict[str, Any] = {}
        for key in keys:
            art = next(a for a in spec.articulations if a.key == key)
            ainfo = manifest["articulations"][key]
            drive = drives[key]
            full = (
                float(np.linalg.norm(art.translate_mm) * 1e-3)
                if art.joint_type == "prismatic"
                else math.radians(float(art.rotate_y_deg))
            )
            assert usd_ctx.open_stage(str(args.usd.resolve()))
            stage = usd_ctx.get_stage()
            scene = PhysxSchema.PhysxSceneAPI.Apply(stage.GetPrimAtPath("/World/PhysicsScene"))
            scene.CreateSolverTypeAttr("TGS")
            # Wafer and arm are not part of this check (the arm at q = 0 is clear of every station).
            for p in ("/World/Wafer", *[x for x in args.deactivate.split(",") if x]):
                prim = stage.GetPrimAtPath(p)
                if prim:
                    prim.SetActive(False)
            mover = stage.GetPrimAtPath(ainfo["mover_prim"])
            cr = PhysxSchema.PhysxContactReportAPI.Apply(mover)
            cr.CreateThresholdAttr().Set(0.0)
            mover_colliders = {
                str(p.GetPath()) for p in Usd.PrimRange(mover) if p.HasAPI(UsdPhysics.CollisionAPI)
            } | {ainfo["mover_prim"]}

            sim = SimulationContext(physics_dt=PHYSICS_DT, rendering_dt=PHYSICS_DT, stage_units_in_meters=1.0)
            sim.initialize_physics()
            mart = SingleArticulation(prim_path=ainfo["articulation_root"], name=f"mech_{key.replace('.', '_')}")
            sim.reset()
            mart.initialize()
            mart.set_joint_positions(np.array([0.0]))
            mart.set_joint_velocities(np.array([0.0]))
            view = mart._articulation_view

            phases, targets, positions = [], [], []
            min_sep = math.inf
            worst = ""
            sim_if = get_physx_simulation_interface()
            for phase, target in stroke_profile(drive, full, PHYSICS_DT):
                view.set_joint_position_targets(np.array([[target]], dtype=float))
                sim.step(render=False)
                q = float(np.asarray(mart.get_joint_positions(), float).reshape(-1)[0])
                phases.append(phase)
                targets.append(target)
                positions.append(q)
                headers, data = sim_if.get_contact_report()
                for h in headers:
                    c0 = str(PhysicsSchemaTools.intToSdfPath(h.collider0))
                    c1 = str(PhysicsSchemaTools.intToSdfPath(h.collider1))
                    if c0 in mover_colliders and c1 in mover_colliders:
                        continue
                    other = c1 if c0 in mover_colliders else c0
                    if other.startswith(ainfo["articulation_root"]):
                        continue
                    for i in range(h.contact_data_offset, h.contact_data_offset + h.num_contact_data):
                        sep = float(data[i].separation)
                        if sep < min_sep:
                            min_sep, worst = sep, f"{other.rsplit('/', 1)[-1]} @ {phase} {target:.4f}"
                if not math.isfinite(q):
                    break
            sim.stop()
            sim.clear_instance()
            res = evaluate_stroke(
                drive, full, phases, targets, positions, min_sep if math.isfinite(min_sep) else 0.0, worst,
                HOLD_WINDOW,
            )
            results[key] = res.as_dict()
            traces[key] = {"phase": phases[::8], "target": targets[::8], "q": positions[::8]}
            print(
                f"[verify_mechanisms] {key:16s}: reached {res.reached_open * 100:.3f} %, hold open "
                f"{res.hold_err_open_mm:.4f} mm, hold closed {res.hold_err_closed_mm:.4f} mm, track "
                f"{res.max_track_err_mm:.4f} mm, pen {res.max_penetration_mm:.4f} mm ({worst}) -> "
                f"{'PASS' if res.passed else 'FAIL'}",
                flush=True,
            )

        report = {
            "schema_version": "1.0",
            "plane_item": "MCORE-270",
            "timestamp_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "mcore_git_sha": spec.mcore_git_sha,
            "transits_geometry_hash16": spec.transits_geometry_hash16,
            "physics_dt_s": PHYSICS_DT,
            "deactivated_prims": [x for x in args.deactivate.split(",") if x],
            "wall_clock_s": round(time.perf_counter() - t0, 2),
            "drives": {k: drives[k].as_dict() for k in keys},
            "results": results,
            "passed": all(r["passed"] for r in results.values()),
        }
        args.out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        args.out_md.write_text(_format_markdown(report), encoding="utf-8")
        if args.trace:
            args.trace.write_text(json.dumps(traces), encoding="utf-8")
        print(f"[verify_mechanisms] wrote {args.out_json} (passed={report['passed']})", flush=True)
        return 0 if report["passed"] else 1
    except Exception:
        import traceback

        traceback.print_exc()
        return 1
    finally:
        sim_app.close()


if __name__ == "__main__":
    sys.exit(main())
