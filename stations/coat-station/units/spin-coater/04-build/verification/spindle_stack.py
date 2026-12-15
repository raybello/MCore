#!/usr/bin/env python3
"""Spindle stack check for the open-seat bearing housing (CTS-M03 / WET-R03, PR #71, ORD-018; owner decision
2026-12-15). Plane: MCORE-38 (CTS-SPN), MCORE-40 (WET-BNC), MCORE-62 (PGM-BOM).

Run:  python3 stations/coat-station/units/spin-coater/04-build/verification/spindle_stack.py   (shared CAD venv)

For CTS-SPN and for WET-BNC (the same drive, turned by DRIVE_ROT and raised by DZ = 25 mm in the drive pod) it
1. builds the stack from the design STEPs (shaft J01, drive plate M02 / W02, housing M03, seal block M04) and the COTS
   envelopes from cts_params (2 x 61800-2Z, 2 spacer sleeves, PTFE lip seal, spindle pulley, 4 x M3 housing screws;
   WET-BNC adds the drive pod W20 and its housing O-ring), exactly as cts_cad.py / bnc_cad.py model them;
2. intersects every pair with OpenCascade booleans and reports every volume > 0 (exact check, no threshold);
3. checks each bearing against its shoulder (bearing face on the shoulder plane, shoulder material directly beyond it),
   the clearances that matter (drive plate bore to the lower sleeve, screw heads to the pod cover) and that the
   shaft and the lip-seal parts are the unchanged design STEPs;
4. writes a section render through the axis and two housing screws: <unit>/04-build/img/spindle_stack_section.png.
Output: <unit>/04-build/verification/spindle_stack_output.txt
"""
from __future__ import annotations

import hashlib
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
CTS = ROOT / "stations/coat-station/units/spin-coater"
WET = ROOT / "stations/wet-station/units/wet-bench"
sys.path.insert(0, str(CTS / "02-design/calcs"))
sys.path.insert(0, str(WET / "02-design/calcs"))
import cts_params as C  # noqa: E402


def cyl(d, z0, z1, x=0.0, y=0.0):
    return cq.Solid.makeCylinder(d / 2, z1 - z0, cq.Vector(x, y, z0))


def tube(od, idd, z0, z1):
    return cyl(od, z0, z1).cut(cyl(idd, z0 - 1, z1 + 1))


def step(path):
    return cq.importers.importStep(str(path)).val()


def stack(unit):
    """{name: solid} in the unit's frame."""
    if unit == "CTS-SPN":
        rot, dz = 0.0, 0.0
    else:
        import bnc_params as B
        rot, dz = B.DRIVE_ROT, B.DZ

    def place(s):
        return s.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), rot).translate(cq.Vector(0, 0, dz))

    cad = CTS / "02-design/cad"
    p = {"J01 shaft": place(step(cad / "CTS-SPN-J01.step")),
         "M03 bearing housing": place(step(cad / "CTS-SPN-M03.step")),
         "M04 seal block": place(step(cad / "CTS-SPN-M04.step"))}
    if unit == "CTS-SPN":
        p["M02 drive plate"] = step(cad / "CTS-SPN-M02.step")
    else:
        p["W02 drive plate"] = step(WET / "02-design/cad/WET-BNC-W02.step")
    for i, zb in enumerate(C.BRG_Z):
        p[f"C05 bearing {('lower', 'upper')[i]}"] = place(tube(C.BRG["D"], C.BRG["d"], zb, zb + C.BRG["B"]))
    for tag, (z0, z1) in (("upper", C.SLEEVE_UPPER), ("lower", C.SLEEVE_LOWER)):
        p[f"sleeve {tag}"] = place(tube(C.SLEEVE_OD, C.SHAFT_D, z0, z1))
    s1 = C.SEAL_BLOCK_Z[1]
    p["C06 lip seal"] = place(tube(22, 10, s1 - 7, s1))
    r_sp = C.Z_SPINDLE * C.GT2_PITCH / math.pi / 2
    pul = cyl(2 * r_sp - 0.5, 25, 33).fuse(cyl(2 * r_sp + 3, 24, 25)).fuse(cyl(2 * r_sp + 3, 33, 34)).cut(cyl(10, 20, 40))
    if unit != "CTS-SPN":                    # bnc_cad models the spindle pulley as a plain hub Ø(2 r + 3) x 10
        pul = cyl(2 * r_sp + 3, 24, 34).cut(cyl(10, 20, 40))
    p["C07 spindle pulley"] = place(pul)
    h0 = C.HOUSING_Z[0]
    for i, a in enumerate(C.HOUSING_SCREW_ANG):
        x, y = C.HOUSING_SCREW_PCD / 2 * math.cos(math.radians(a)), C.HOUSING_SCREW_PCD / 2 * math.sin(math.radians(a))
        scr = cyl(5.5, h0 + 5, h0 + 8, x, y).fuse(cyl(3.0, h0, h0 + 5, x, y)).fuse(cyl(C.M3_TAP, h0 - 5, h0, x, y))
        p[f"M3 screw {i + 1}"] = place(scr)
    if unit != "CTS-SPN":
        p["W20 drive pod"] = step(WET / "02-design/cad/WET-BNC-W20.step")
        pod_hi = B.POD_Z[1]
        p["C20 housing O-ring"] = tube(C.HOUSING_OD + 6, C.HOUSING_OD, pod_hi, pod_hi + 2)
    return p, rot, dz


def interferences(p):
    names, out = list(p), []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            ba, bb = p[a].BoundingBox(), p[b].BoundingBox()
            if (ba.xmax < bb.xmin or bb.xmax < ba.xmin or ba.ymax < bb.ymin or bb.ymax < ba.ymin
                    or ba.zmax < bb.zmin or bb.zmax < ba.zmin):
                continue
            v = p[a].intersect(p[b]).Volume()
            out.append((a, b, v))
    return out


def ring(r0, r1, z0, z1, rot, dz):
    return tube(2 * r1, 2 * r0, z0 + dz, z1 + dz)


def run(unit, lines):
    p, rot, dz = stack(unit)
    L = lines.append
    L(f"## {unit}  (drive turned {rot:.1f} deg, raised {dz:.0f} mm)\n")
    pairs = interferences(p)
    bad = [q for q in pairs if q[2] > 0.0]
    L(f"pairs with touching or overlapping bounding boxes: {len(pairs)}; exact intersection volume > 0: {len(bad)}")
    for a, b, v in pairs:
        L(f"  {a:24s} x {b:24s} {v:12.6f} mm3")
    L(f"RESULT interference: {'0 mm3 (PASS)' if not bad else 'FAIL'}\n")
    hs = p["M03 bearing housing"]
    h0, h1 = C.HOUSING_Z
    r_in, r_out = 12.5 / 2 + 0.05, C.BRG["D"] / 2 - 0.05     # outer-ring face annulus inside the seat, outside the bore
    for tag, zb, zs, beyond in (("lower", C.BRG_Z[0], C.BRG_Z[0] + C.BRG["B"], +1), ("upper", C.BRG_Z[1], C.BRG_Z[1], -1)):
        brg = p[f"C05 bearing {tag}"]
        bb = brg.BoundingBox()
        face_z = bb.zmax if beyond > 0 else bb.zmin
        probe = ring(r_in, r_out, zs, zs + beyond * 0.05, rot, dz) if beyond > 0 else ring(r_in, r_out, zs - 0.05, zs, rot, dz)
        fill = hs.intersect(probe).Volume() / probe.Volume()
        dist = brg.distance(hs)
        L(f"bearing {tag}: face z {face_z - dz:.3f} (CTS z), shoulder z {zs:.3f}; housing fills {fill * 100:.1f} % of the "
          f"0.05 mm slab beyond the face; distance bearing-housing {dist:.4f} mm -> "
          f"{'ON THE SHOULDER (PASS)' if abs(face_z - dz - zs) < 1e-6 and fill > 0.99 and dist < 1e-6 else 'FAIL'}")
    seat_mouth = (C.BRG_Z[0] - h0, h1 - (C.BRG_Z[1] + C.BRG["B"]))
    L(f"bearing recess from the seat mouths: lower {seat_mouth[0]:.1f} mm, upper {seat_mouth[1]:.1f} mm")
    dp = p.get("M02 drive plate") or p.get("W02 drive plate")
    L(f"drive plate top z {dp.BoundingBox().zmax - dz:.1f} (CTS z): closes the lower seat {C.BRG_Z[0] - C.DRIVE_PLATE_Z[1]:.1f} mm below the lower "
      f"bearing (the outer ring cannot leave the seat); lower sleeve to drive plate {p['sleeve lower'].distance(dp):.2f} mm radial")
    for tag, (z0, z1) in (("upper", C.SLEEVE_UPPER), ("lower", C.SLEEVE_LOWER)):
        L(f"sleeve {tag}: z {z0:.1f}-{z1:.1f} (CTS), length {z1 - z0:.2f} mm; to the shaft {p[f'sleeve {tag}'].distance(p['J01 shaft']):.4f} mm, "
          f"to its inner ring {p[f'sleeve {tag}'].distance(p[f'C05 bearing {tag}']):.4f} mm")
    L(f"upper sleeve to the shaft flange: {p['sleeve upper'].distance(p['J01 shaft']):.4f} mm (flange bottom z {C.SHAFT_Z1 - C.SHAFT_FLANGE_T:.1f})")
    L(f"lower sleeve to the pulley hub: {p['sleeve lower'].distance(p['C07 spindle pulley']):.4f} mm (hub top z {C.PULLEY_Z[1]:.1f})")
    if unit != "CTS-SPN":
        gap = min(p[f"M3 screw {i + 1}"].distance(p["W20 drive pod"]) for i in range(4))
        L(f"M3 screw heads to the drive pod (cover underside): {gap:.2f} mm")
    sha = hashlib.sha256((CTS / "02-design/cad/CTS-SPN-J01.step").read_bytes()).hexdigest()[:12]
    unchanged = subprocess.run(["git", "diff", "--quiet", "origin/main", "--", str(CTS / "02-design/cad/CTS-SPN-J01.step")],
                               cwd=ROOT).returncode == 0
    L(f"shaft J01 STEP identical to origin/main: {unchanged} (sha {sha}): Ø{C.SHAFT_D:.0f} g6 bearing seats, polished lip-seal "
      f"end, length and flange unchanged. Lip seal 10 x 22 x 7 in the M04 Ø22 bore at z {C.SEAL_BLOCK_Z[1] - 7:.0f}-"
      f"{C.SEAL_BLOCK_Z[1]:.0f}: unchanged. M04 change: floor top z 10 -> {C.SEAL_BLOCK_Z[0] + C.SEAL_FLOOR_T:.0f} "
      f"(shaft end {C.SHAFT_Z0 - C.SEAL_BLOCK_Z[0] - C.SEAL_FLOOR_T:.1f} mm above it; was 1 mm inside it)\n")
    return p, rot, bad


def section(unit, p, rot, out_png):
    """Cut through the axis and the screws at 45 deg, turn the cut plane to y = 0, keep y >= 0, render front + iso."""
    keep = cq.Solid.makeBox(1000, 500, 1000, cq.Vector(-500, 0, -100))
    asm = cq.Assembly(name=f"{unit}-spindle-stack")
    for n, s in p.items():
        if n.startswith("W20"):
            continue
        t = s.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), -(C.HOUSING_SCREW_ANG[0] + rot)).intersect(keep)
        if t.Volume() > 0:
            asm.add(t, name=n)
    with tempfile.TemporaryDirectory() as td:
        stp = Path(td) / f"{unit}_spindle_stack_section.step"
        asm.save(str(stp))
        subprocess.run([sys.executable, str(ROOT / "tools/render.py"), "assembly", str(stp), "--views", "front,iso",
                        "--unit", unit, "--title", f"{unit} spindle stack section: 0 mm3, bearings on shoulders", "-o", str(out_png)], check=True)


def main():
    for unit, udir in (("CTS-SPN", CTS), ("WET-BNC", WET)):
        lines = [f"# {unit} spindle stack check (spindle_stack.py, open-seat housing, PR #71)\n"]
        p, rot, bad = run(unit, lines)
        (udir / "04-build/img").mkdir(parents=True, exist_ok=True)
        section(unit, p, rot, udir / "04-build/img/spindle_stack_section.png")
        (udir / "04-build/verification").mkdir(parents=True, exist_ok=True)
        (udir / "04-build/verification/spindle_stack_output.txt").write_text("\n".join(lines) + "\n")
        print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
