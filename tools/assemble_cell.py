#!/usr/bin/env python3
"""Assemble the full MCore cell from unit CAD (ADR-0018) and render it.

  python3 tools/assemble_cell.py [--no-step] [--no-glb] [--png docs/img/mcore-cell.png]

Reads 00-program/units.yaml (hardware and electronics units), 00-program/layout/placements.yaml and
00-program/layout/materials.yaml. For each unit it loads <unit>/02-design/cad/export/<UNIT>.step (or the mapped
`step:` of its placement entry), places it in the bench frame and writes:

  build/cell.step        one assembly, a sub-assembly per unit at its placement, part colours
  build/cell.glb         Blender-ready (glTF 2.0 PBR materials; metres, Y up per glTF; Blender imports Z up)
  build/cell_report.md   per-unit source, part count, bounding box, materials coverage, warnings
  docs/img/mcore-cell.png  fixed isometric camera (MAIN_VIEW, from the front-left corner), part colours

A unit without CAD is drawn as a labelled translucent envelope box (placements.yaml `envelope:`), so the image shows
the whole cell from day one. Placement problems (unit outside the bench envelope, bounding-box overlap between
groups, missing STEP or placement) are printed as warnings; the exit code is 0 unless an input cannot be read.
"""
from __future__ import annotations

import argparse
import fnmatch
import sys
from pathlib import Path

import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render as R  # noqa: E402

# Camera of the main cell render (docs/img/mcore-cell.png): a tools/render.py VIEWS name. "iso-left" puts the eye
# above the front-left corner, so the front of the cell (doors, operator panel) is on the right of the picture.
MAIN_VIEW = "iso-left"

ROOT = R.ROOT
LAYOUT = ROOT / "00-program" / "layout"
BUILD = ROOT / "build"
PNG = ROOT / "docs" / "img" / "mcore-cell.png"
HW_KINDS = ("hardware", "electronics")


def export_path(unit: dict) -> Path:
    return ROOT / unit["path"] / "02-design" / "cad" / "export" / f"{unit['id']}.step"


def frame_matrix(name: str | None, frames: dict, depth=0) -> np.ndarray:
    if not name:
        return np.eye(4)
    if depth > 8 or name not in frames:
        raise KeyError(f"placements.yaml: unknown or cyclic frame '{name}'")
    f = frames[name]
    return frame_matrix(f.get("frame"), frames, depth + 1) @ R.transform(f.get("position", [0, 0, 0]),
                                                                       f.get("rotation", [0, 0, 0]))


def aabb_overlap(a, b) -> float:
    lo = np.maximum(a[0], b[0])
    hi = np.minimum(a[1], b[1])
    d = np.clip(hi - lo, 0, None)
    return float(d.prod())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-step", action="store_true", help="skip build/cell.step")
    ap.add_argument("--no-glb", action="store_true", help="skip build/cell.glb")
    ap.add_argument("--png", default=str(PNG), help="render path ('' to skip)")
    ap.add_argument("--size", type=int, nargs=2, default=[1600, 1100])
    ap.add_argument("--out", default=str(BUILD), help="output folder for cell.step / cell.glb / cell_report.md")
    ap.add_argument("--update-readme", metavar="SHA", help="only rewrite the README image caption for commit SHA")
    ap.add_argument("--run-url", help="CI run URL for the artifact link (with --update-readme)")
    a = ap.parse_args(argv)
    if a.update_readme:
        print("README updated" if update_readme(a.update_readme, a.run_url) else "README unchanged")
        return 0

    registry = yaml.safe_load((ROOT / "00-program" / "units.yaml").read_text())
    layout = yaml.safe_load((LAYOUT / "placements.yaml").read_text())
    mats = R.Materials(LAYOUT / "materials.yaml")
    frames = layout.get("frames") or {}
    entries = layout.get("units") or {}
    bench = layout["bench"]["size"]
    hw = [u for u in registry["units"] if u["kind"] in HW_KINDS]
    warnings: list[str] = []
    for uid in sorted(set(entries) - {u["id"] for u in hw}):
        warnings.append(f"{uid}: placement entry for a unit that is not a hardware/electronics unit in units.yaml")

    meshes: list[R.Mesh] = []
    rows, boxes, step_units = [], {}, []
    for unit in hw:
        uid = unit["id"]
        e = entries.get(uid)
        if e is None:
            warnings.append(f"{uid}: no entry in 00-program/layout/placements.yaml; not drawn")
            rows.append((uid, "missing", "-", 0, "-", "-"))
            continue
        m = frame_matrix(e.get("frame"), frames) @ R.transform(e.get("position", [0, 0, 0]), e.get("rotation", [0, 0, 0]))
        exp = export_path(unit)
        step = exp if exp.exists() else (ROOT / e["step"] if e.get("step") else None)
        src = "export" if exp.exists() else ("mapped" if step else "envelope")
        if step is not None and not step.exists():
            warnings.append(f"{uid}: STEP {step.relative_to(ROOT)} not found; drawn as envelope")
            step, src = None, "envelope"
        if step is not None:
            parts = R.read_step(step)
            skip = e.get("exclude") or []
            parts = [p for p in parts if not any(fnmatch.fnmatchcase(p.name, s) for s in skip)]
            um = R.meshes_from_parts(parts, uid, mats, m)
            meshes += um
            if not um:
                warnings.append(f"{uid}: STEP {step.relative_to(ROOT)} has no geometry")
                continue
            lo = np.min([x.vertices.min(0) for x in um], axis=0)
            hi = np.max([x.vertices.max(0) for x in um], axis=0)
            unmatched = [x.name.split("/", 1)[1] for x in um if x.look.source in ("default", "step")]
            if unmatched:
                warnings.append(f"{uid}: {len(unmatched)} of {len(um)} parts have no materials.yaml entry "
                                f"({', '.join(unmatched[:4])}{' …' if len(unmatched) > 4 else ''})")
            step_units.append((uid, parts, m, [mats.resolve(uid, q) for q in parts]))
            rows.append((uid, src, str(step.relative_to(ROOT)), len(um),
                         " … ".join(f"({', '.join(f'{v:.0f}' for v in p)})" for p in (lo, hi)),
                         f"{len(unmatched)} default"))
        else:
            env = e.get("envelope")
            if not env:
                warnings.append(f"{uid}: no STEP and no envelope in placements.yaml; not drawn")
                rows.append((uid, "missing", "-", 0, "-", "-"))
                continue
            lo, hi = np.array(env["min"], float), np.array(env["max"], float)
            v, f = R.box_mesh(lo, hi)
            look = mats.resolve(uid, "envelope")
            if look.source == "default":
                look = mats.envelope_look()
            meshes.append(R.Mesh(name=f"{uid}/envelope", vertices=v, faces=f, look=look, outline=True, label=uid))
            step_units.append((uid, None, (lo, hi), [look]))
            rows.append((uid, "envelope", "-", 0, f"({', '.join(f'{x:.0f}' for x in lo)}) … "
                         f"({', '.join(f'{x:.0f}' for x in hi)})", "-"))
        boxes[uid] = (np.array(lo), np.array(hi), e.get("group", uid))

    # placement checks
    tol = 1.0
    for uid, (lo, hi, _) in boxes.items():
        out = [f"{ax} {lo[i]:.1f}…{hi[i]:.1f}" for i, ax in enumerate("xyz") if lo[i] < -tol or hi[i] > bench[i] + tol]
        if out:
            warnings.append(f"{uid}: outside the bench envelope 0…{bench[0]} × 0…{bench[1]} × 0…{bench[2]} mm "
                            f"(SYS-001): {', '.join(out)}")
    ids = list(boxes)
    for i, u in enumerate(ids):
        for w in ids[i + 1:]:
            gu, gw = boxes[u][2], boxes[w][2]
            if "container" in (gu, gw) or gu == gw:
                continue
            vol = aabb_overlap(boxes[u][:2], boxes[w][:2])
            if vol > 1000.0:
                warnings.append(f"{u} ↔ {w}: bounding boxes overlap by {vol / 1000:.0f} cm³ (groups {gu}/{gw})")

    out_dir = Path(a.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    n_cad = sum(1 for r in rows if r[1] in ("export", "mapped"))
    if not a.no_step:
        write_step(step_units, out_dir / "cell.step")
    if not a.no_glb:
        R.write_glb(meshes, out_dir / "cell.glb")
    if a.png:
        cam = R.Camera.named(MAIN_VIEW, (np.zeros(3), np.array(bench, float)))
        cam.margin = 0.03
        im = R.render(meshes, cam, size=tuple(a.size), title="MCore cell",
                      caption=f"{n_cad} of {len(hw)} hardware units from CAD · blue boxes: envelopes of units without "
                              f"CAD yet (plan.md 3.1) · bench frame mm, origin front-left")
        Path(a.png).parent.mkdir(parents=True, exist_ok=True)
        im.save(a.png, optimize=True)

    report = ["# Cell assembly report (generated by tools/assemble_cell.py — do not edit)", "",
              f"{n_cad} of {len(hw)} hardware/electronics units from CAD; the rest are envelopes.", "",
              "| Unit | Source | STEP | Parts | Bounding box, bench mm | Materials |", "|---|---|---|---|---|---|"]
    report += [f"| {r[0]} | {r[1]} | `{r[2]}` | {r[3]} | {r[4]} | {r[5]} |" for r in rows]
    report += ["", f"## Warnings ({len(warnings)})", ""] + [f"* {w}" for w in warnings]
    (out_dir / "cell_report.md").write_text("\n".join(report) + "\n")
    for w in warnings:
        print(f"WARN  {w}")
    print(f"assemble_cell: {n_cad}/{len(hw)} units from CAD, {len(meshes)} meshes, {len(warnings)} warnings")
    return 0


README_START = "<!-- cell-render:start"
README_END = "<!-- cell-render:end -->"
ARTIFACTS = "https://github.com/raybello/MCore/actions/workflows/cell-render.yml?query=branch%3Amain+is%3Asuccess"


def update_readme(sha: str, run_url: str | None) -> bool:
    """Rewrite the README image block with the commit date and short sha; True if the file changed."""
    import subprocess
    date = subprocess.run(["git", "-C", str(ROOT), "show", "-s", "--format=%cs", sha], check=True,
                          capture_output=True, text=True).stdout.strip()
    short = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short=7", sha], check=True,
                           capture_output=True, text=True).stdout.strip()
    link = run_url + "#artifacts" if run_url else ARTIFACTS
    block = (f"{README_START} (updated by .github/workflows/cell-render.yml; do not edit by hand) -->\n"
             f"![MCore full cell, rendered from the unit CAD](docs/img/mcore-cell.png)\n\n"
             f"*Full cell, auto-rendered from CAD on {date} ({short}).* Solid parts come from each unit's CAD; translucent\n"
             f"blue boxes are envelopes of units without CAD yet. Download the latest\n"
             f"[cell.glb / cell.step (CI artifacts)]({link}) for Blender or SolidCraft"
             + (f"\n([all runs]({ARTIFACTS}))" if run_url else "") + f".\n{README_END}")
    path = ROOT / "README.md"
    text = path.read_text()
    i, j = text.index(README_START), text.index(README_END) + len(README_END)
    new = text[:i] + block + text[j:]
    if new != text:
        path.write_text(new)
    return new != text


def write_step(step_units, path: Path) -> None:
    import cadquery as cq

    cell = cq.Assembly(name="MCore_cell")
    for uid, parts, m, looks in step_units:
        if parts is None:                       # envelope box, bench coordinates
            lo, hi = m
            size = hi - lo
            box = cq.Workplane().box(*size, centered=False)
            c = looks[0]
            cell.add(box, name=f"{uid}_envelope", loc=cq.Location(cq.Vector(*lo)),
                     color=cq.Color(*c.colour, c.opacity))
            continue
        sub = cq.Assembly(name=uid)
        names: set[str] = set()
        for p, look in zip(parts, looks):
            n = p.name.replace("/", "_")
            while n in names:
                n += "_"
            names.add(n)
            sub.add(cq.Shape.cast(p.shape), name=n, color=cq.Color(*look.colour, look.opacity))
        cell.add(sub, name=uid, loc=cq.Location(R.occ_trsf(m)))
    path.parent.mkdir(parents=True, exist_ok=True)
    (cell.export if hasattr(cell, "export") else cell.save)(str(path))


if __name__ == "__main__":
    sys.exit(main())
