#!/usr/bin/env python3
"""Export the SW-ORC twin's geometry to a twin pack for the Phase 3 GPU clearance evaluator (MCORE-265).

Plane: [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) (SW-ORC)

The GPU evaluator must check the same bodies as the authoritative twin (``mcore_orc.twin`` / ``mcore_twin_native``),
so this script builds a live ``mcore_orc.twin.validator.Twin`` and writes what it holds: every static body (bench mm
meshes, unit, station, part, tessellation deviation, articulation, structure / cradle / mount flags), the moving
bodies (ARM-INT link point models, the changer and docking-tool cylinders, the ARM-WEE fork mesh, the ICD-03 tine
boxes), the vendor B601-DM collision meshes of the self check, the shutter band box and the kinematic constants of
``mcore_orc.kinematics``. **No rule value is written**: the evaluator reads them from ``twin.yaml`` (and
``selfcol.py``) at run time (``mcore_isaac_rl.twin_rules``). The pack records the twin.yaml hash and the transits
geometry hash, so a stale pack is refused.

Needs the SW-ORC environment (python-fcl, trimesh). On RBPC it runs in WSL (``~/venvs/mcore-twin``), where the
native twin is built too:

    ~/venvs/mcore-twin/bin/python scripts/export_twin_pack.py --out outputs/twin_pack/twin_pack.npz
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
REPO = PKG.parents[6]
ORC = REPO / "platform" / "software" / "units" / "orchestrator" / "02-design" / "orc"
sys.path.insert(0, str(ORC))
sys.path.insert(0, str(PKG))

from mcore_isaac_rl.cell_spec import compute_transits_geometry_hash, get_git_sha  # noqa: E402

PACK_VERSION = 1


def _sha16(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:16]


def build_pack(tw) -> dict[str, np.ndarray]:
    """Arrays of the pack, from a live twin (static scene as configured: all tools parked, lids closed)."""
    import mcore_orc.kinematics as K
    from mcore_orc.twin import selfcol

    cfg = tw.cfg
    arts = cfg.get("articulations", {})
    st_rules = (cfg.get("structure") or {}).get("rules", {})
    cr = (cfg.get("structure") or {}).get("cradle") or {}
    out: dict[str, np.ndarray] = {}
    meta_static = []
    for i, sb in enumerate(tw.static):
        out[f"s{i}::v"] = np.asarray(sb.verts, np.float64)
        out[f"s{i}::f"] = np.asarray(sb.faces, np.int32)
        art = None
        if sb.articulation and sb.articulation in arts:
            a = arts[sb.articulation]
            from mcore_orc.twin.validator import hinge_x

            m1 = tw.articulation_matrix(sb.articulation, 1.0, sb)
            pivot = [hinge_x(a, sb.verts), 0.0, float(a.get("hinge_z", sb.verts[:, 2].max()))] \
                if "rotate_y_deg" in a else [0.0, 0.0, 0.0]
            art = {"key": sb.articulation, "translate": list(map(float, a.get("translate", [0, 0, 0]))),
                   "rotate_y_deg": float(a.get("rotate_y_deg", 0.0)), "overhead": bool(a.get("overhead", False)),
                   "pivot": [float(v) for v in pivot], "m1": m1.tolist()}
        part = sb.key.split(":", 1)[1] if ":" in sb.key else ""
        meta_static.append({
            "key": sb.key, "unit": sb.unit, "station": sb.station, "part": part, "deviation": float(sb.deviation),
            "structure": sb.station in st_rules, "mount": "|mount:" in sb.key,
            "cradle": bool(cr) and tw._is_cradle(sb), "articulation": art,
        })
    out["static_meta"] = np.array(json.dumps(meta_static))

    meta_moving = []
    pts = K.link_points()
    for i, body in enumerate(tw.links, start=1):
        P = pts[K.LINK_NAMES[i]]
        out[f"m:{body.name}::spheres"] = np.column_stack([P[:, :3] * 1000.0, P[:, 3] * 1000.0])
        out[f"m:{body.name}::aabb"] = np.asarray(body.local_verts, np.float64)
        meta_moving.append({"name": body.name, "kind": "link", "frame": f"fr{i}", "deviation": 0.0})
    for name in ("fork", "none", "docking"):
        b = tw.tools[name]
        out[f"m:{b.name}::v"] = np.asarray(b.local_verts, np.float64)
        out[f"m:{b.name}::f"] = np.asarray(b.local_faces, np.int32)
        meta_moving.append({"name": b.name, "kind": "tool", "frame": "flange", "deviation": float(b.deviation)})
    nb = tw.neck
    out[f"m:{nb.name}::v"] = np.asarray(nb.local_verts, np.float64)
    out[f"m:{nb.name}::f"] = np.asarray(nb.local_faces, np.int32)
    out[f"m:{nb.name}::aabb"] = np.asarray(nb.aabb_verts, np.float64)
    meta_moving.append({"name": nb.name, "kind": "tool", "frame": "flange", "deviation": float(nb.deviation)})
    tb = tw.tines
    out[f"m:{tb.name}::v"] = np.asarray(tb.local_verts, np.float64)
    out[f"m:{tb.name}::f"] = np.asarray(tb.local_faces, np.int32)
    meta_moving.append({"name": tb.name, "kind": "tool", "frame": "paddle", "deviation": 0.0})
    wb = tw.wafer
    out["twin_wafer::v"] = np.asarray(wb.local_verts, np.float64)   # the twin's 0.6 mm prism (reference only)
    meta_moving.append({"name": "wafer", "kind": "wafer", "frame": "paddle", "deviation": 0.0})
    out["moving_meta"] = np.array(json.dumps(meta_moving))

    links = selfcol._links()
    z = np.load(selfcol.DATA, allow_pickle=False)
    for ln in selfcol.LINKS:
        out[f"v:{ln}::v"] = z[f"{ln}::v"].astype(np.float64)
        out[f"v:{ln}::f"] = z[f"{ln}::f"].astype(np.int32)
        out[f"v:{ln}::dev"] = np.array(float(links[ln][1]))
    out["self_meta"] = np.array(json.dumps({"links": selfcol.LINKS, "tool_bodies": list(selfcol.TOOL_BODIES),
                                            "mounted_on": selfcol.MOUNTED_ON}))

    lo, hi = tw.band_box()
    out["band_box"] = np.vstack([lo, hi]).astype(np.float64)
    out["walls"] = np.array(json.dumps(cfg["walls"]))

    out["kin::mount"] = K.MOUNT.T()
    out["kin::fixed"] = np.stack([np.asarray(j, float) for j in K.JOINT_FIXED])
    out["kin::zsign"] = np.array([int(j[2][2]) for j in K.URDF_JOINTS], np.int32)
    out["kin::q_lo"] = np.asarray(K.Q_LO, float)
    out["kin::q_hi"] = np.asarray(K.Q_HI, float)
    out["kin::scalars"] = np.array(json.dumps({
        "flange_z6": K.FLANGE_Z6, "deck_top_z": K.DECK_TOP_Z, "fork_crank": K.FORK_CRANK,
        "r_flange_paddle": np.asarray(K.R_FLANGE_PADDLE, float).tolist(),   # MCORE-266 Step 0b
        "park_deg": list(K.PARK_DEG), "park_exit_deg": list(K.PARK_EXIT_DEG), "hub_deg": list(K.HUB_DEG),
        "fork_t_tcp": [float(v) for v in K.TOOLS["fork"].t_tcp],
        "t_tcp": {n: [float(v) for v in K.TOOLS[n].t_tcp] for n in ("fork", "none", "docking")},
    }))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=PKG / "outputs" / "twin_pack" / "twin_pack.npz")
    args = ap.parse_args()
    from mcore_orc.twin.validator import CONFIG, Twin

    t0 = time.time()
    tw = Twin()
    arrays = build_pack(tw)
    full, short = compute_transits_geometry_hash(REPO)
    arrays["pack_meta"] = np.array(json.dumps({
        "version": PACK_VERSION, "twin_yaml_sha16": _sha16(CONFIG), "geometry_hash16": short,
        "mcore_git_sha": get_git_sha(REPO), "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "n_static": len(tw.static), "build_s": round(time.time() - t0, 1),
    }))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(args.out, **arrays)
    tris = sum(len(s.faces) for s in tw.static)
    print(f"wrote {args.out} ({args.out.stat().st_size / 1e6:.1f} MB): {len(tw.static)} static bodies, "
          f"{tris} triangles, geometry {short}, {time.time() - t0:.1f} s")


if __name__ == "__main__":
    main()
