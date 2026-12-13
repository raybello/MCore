#!/usr/bin/env python3
"""Inspection-objective adapter (owner request, MCORE-79): Nikon CFI60 20x (female M25 x 0.75) to the PRS-OPT
objective seat (Mitutoyo interface: Ø34 clamp barrel + shoulder + male M26 x 0.706 stub). CadQuery >= 2.4.

    python3 nikon_adapter.py      # writes the files below and nikon_adapter_report.md next to this file

Outputs
  opt_nikon_adapter.step          default fit (B), at its assembly position (seat face at z = 60 above focus)
  opt_nikon_adapter_B.stl         print files, print orientation (Nikon seat face on the bed, z = 0)
  opt_nikon_adapter_A.stl / _C.stl  tight / loose thread variants (pick after the coupon)
  opt_nikon_adapter_T.stl         fallback: plain Ø24.25 bore to chase with an M25 x 0.75 tap
  opt_nikon_thread_coupon.stl     3 short rings (A, B, C = 1, 2, 3 notches): female M25 + male M26 stub
Dimensions: nikon_adapter_params.py. Threads are true helical ISO 60° profiles with radial fit offsets.
"""
from __future__ import annotations

import math
from pathlib import Path

import cadquery as cq

import nikon_adapter_params as N

HERE = Path(__file__).resolve().parent
TAN30 = math.tan(math.radians(30))


def h1(p):
    """ISO basic thread engagement depth H1 = 5/8 H, H = 0.866 P."""
    return 0.625 * math.sqrt(3) / 2 * p


def revolve(pts):
    """Revolve a closed (r, z) half-section about Z."""
    return cq.Workplane("XZ").polyline(pts).close().revolve(360, (0, 0, 0), (0, 1, 0))


def _profile(r_base, r_crest, pitch):
    """ISO-style 60° trapezoid in (r, dz): crest width P/8 at r_crest, widening towards r_base."""
    wc = pitch / 8
    wb = wc + 2 * TAN30 * abs(r_crest - r_base)
    assert wb < pitch, "profile wider than the pitch"
    return [(r_base, -wb / 2), (r_crest, -wc / 2), (r_crest, wc / 2), (r_base, wb / 2)]


def helical_ridge(r_base, r_crest, pitch, z0, z1, phase, ruled=False):
    """Right-hand helical thread tooth from z0 to z1, start rotated by `phase` degrees.

    ruled=False: profile swept along a helix (Frenet); ruled=True: four ruled helicoidal faces between helices
    at the profile corners plus planar end caps. OCC booleans with either can fail silently at some phases, so
    every use is volume-checked and retried (first_ok)."""
    prof = _profile(r_base, r_crest, pitch)
    if ruled:
        hel = [cq.Wire.makeHelix(pitch, z1 - z0, r, center=cq.Vector(0, 0, z0 + dz)).Edges()[0] for r, dz in prof]
        faces = [cq.Face.makeRuledSurface(hel[i], hel[(i + 1) % 4]) for i in range(4)]
        for end in ("startPoint", "endPoint"):
            faces.append(cq.Face.makeFromWires(cq.Wire.makePolygon([getattr(h, end)() for h in hel], close=True)))
        solid = cq.Solid.makeSolid(cq.Shell.makeShell(faces))
        if solid.Volume() < 0:
            solid = cq.Solid(solid.wrapped.Reversed())
        wp = cq.Workplane().add(solid)
    else:
        helix = cq.Wire.makeHelix(pitch, z1 - z0, min(r_base, r_crest))
        wp = cq.Workplane("XZ").polyline(prof).close().sweep(cq.Workplane().add(helix), isFrenet=True)
        wp = wp.translate((0, 0, z0))
    return wp.rotate((0, 0, 0), (0, 0, 1), phase)


PHASES = (0.0, 17.3, 5.0, 29.0, 41.0, 61.0, 79.0)   # deg, helix start angle (clocking is irrelevant)


def _ok(wp, expect, tol, what):
    """OCC helical booleans can fail silently (dropped core, uncut groove): compare with the analytic volume."""
    v = wp.val().Volume()
    if not (wp.val().isValid() and len(wp.solids().vals()) == 1 and abs(v - expect) <= tol * abs(expect)):
        raise ValueError(f"{what}: volume {v:.1f} vs expected {expect:.1f}")
    return v


def band(r_in, r_out, pitch):
    """Thread-tooth volume per mm of length between r_in and r_out (60° trapezoid, crest P/8 at the far end)."""
    w_far = pitch / 8
    w_near = w_far + 2 * TAN30 * (r_out - r_in)
    return (w_far + w_near) / 2 / pitch * math.pi * (r_out ** 2 - r_in ** 2)


def first_ok(build, what):
    """Try the helix start phases until one passes the volume check; thread clocking is irrelevant (axial seat)."""
    errors = []
    for ph in PHASES:
        try:
            return build(ph)
        except ValueError as e:
            errors.append(f"{ph}: {e}")
    raise RuntimeError(f"{what}: OCC boolean failed at every phase: " + "; ".join(errors))


def part(fit: str, body_l: float, f_len: float, stub_l: float, od: float, ribs: bool) -> cq.Workplane:
    """Adapter in print orientation: Nikon seat face at z = 0, M26 stub on top."""
    tap = fit == "T"
    c = N.FITS[N.DEFAULT_FIT if tap else fit]
    # female M25 x 0.75
    pf = N.NIK_THREAD_P
    r_fb = N.TAP_BORE_D / 2 if tap else (N.NIK_THREAD_D - 2 * h1(pf)) / 2 + c    # minor (bore) radius
    r_rel = N.F_RELIEF_D / 2
    r_rib_o, r_rib_i = N.ADP_BORE_D / 2, N.ADP_CLEAR_D / 2
    r_sb = N.STUB_BORE_D / 2
    ch, fc = N.ENTRY_CHAMFER, N.FOOT_CHAMFER
    z_rel = f_len + N.F_RELIEF_L                     # top of the thread relief
    # inner wall going up: entry chamfer, thread, relief, 45° cone in to the rib bore (or stub bore)
    r_after = r_rib_o if ribs else r_sb
    inner = [(r_fb + ch, 0.0), (r_fb, ch), (r_fb, f_len), (r_rel, f_len), (r_rel, z_rel),
             (r_after, z_rel + (r_rel - r_after))]
    z = z_rel + (r_rel - r_after)
    if ribs:
        step = r_rib_o - r_rib_i                     # 45° cone height = radial step
        while z + N.RIB_PITCH + step <= body_l:      # sawtooth: vertical, 45° cone in, flat step out
            inner += [(r_rib_o, z + N.RIB_PITCH - step), (r_rib_i, z + N.RIB_PITCH), (r_rib_o, z + N.RIB_PITCH)]
            z += N.RIB_PITCH
        inner += [(r_rib_o, body_l - (r_rib_o - r_sb))]
    assert z <= body_l, "body too short for the thread, relief and cone"
    inner.append((r_sb, body_l))
    top = body_l + stub_l
    outer = [(od / 2 - fc, 0.0), (od / 2, fc), (od / 2, body_l)]
    body = revolve(outer + list(reversed(inner)))  # closes back to the outer foot along the seat face
    v_body = body.val().Volume()
    if not tap:
        r_root = N.NIK_THREAD_D / 2 + c + 0.05
        groove = band(r_fb, r_root, pf) * (f_len - ch / 2)

        def female(ph, blank=body):
            cut = blank.cut(helical_ridge(r_fb - 0.1, r_root, pf, -2 * pf, f_len + 0.3, ph))
            _ok(cut, v_body - groove, 0.3 * groove / v_body, "female thread cut")
            return cut
        body = first_ok(female, "female thread")
    # male M26 x 0.706 stub
    pm = N.MIT_THREAD_P
    r_maj = N.MIT_THREAD_D / 2 - c
    r_core = r_maj - h1(pm) - 0.08
    core = math.pi * (r_core ** 2 - r_sb ** 2) * (stub_l + 0.2)
    ridge = band(r_core, r_maj, pm) * (stub_l - ch / 2)
    env = revolve([(r_sb, body_l - 0.2), (r_maj + 0.01, body_l - 0.2), (r_maj + 0.01, top - ch),
                   (r_maj + 0.01 - ch, top), (r_sb, top)])

    def male(ph):
        st = revolve([(r_sb, body_l - 0.2), (r_core, body_l - 0.2), (r_core, top), (r_sb, top)])
        st = st.union(helical_ridge(r_core - 0.05, r_maj, pm, body_l - 2 * pm, top + pm, ph, ruled=True)).intersect(env)
        _ok(st, core + ridge, 0.3 * ridge / (core + ridge), "male thread stub")
        return st
    stub = first_ok(male, "male thread")
    out = body.union(stub)
    overlap = math.pi * (r_core ** 2 - r_sb ** 2) * 0.2
    _ok(out, body.val().Volume() + stub.val().Volume() - overlap, 0.01, "join")
    return out


def adapter(fit: str) -> cq.Workplane:
    return part(fit, N.ADP_BODY_L, N.F_THREAD_L, N.MIT_STUB_L, N.ADP_OD, ribs=True)


def coupon() -> cq.Workplane:
    rings = None
    for i, fit in enumerate(("A", "B", "C")):
        r = part(fit, N.CPN_BASE_L, N.CPN_F_L, N.CPN_STUB_L, N.CPN_OD, ribs=False)
        for k in range(i + 1):                        # 1, 2, 3 notches on the OD = fit A, B, C
            a = math.radians(-20 + 20 * k)
            notch = (cq.Workplane("XY").workplane(offset=-1).center(N.CPN_OD / 2 * math.cos(a), N.CPN_OD / 2 * math.sin(a))
                     .circle(0.8).extrude(N.CPN_BASE_L + 2))
            r = r.cut(notch)
        r = r.translate((i * N.CPN_SPACING, 0, 0))
        rings = r if rings is None else rings.union(r)
    return rings


def stl(wp, name):
    cq.exporters.export(wp, str(HERE / name), tolerance=0.01, angularTolerance=0.1)


def main() -> None:
    lines = ["# Nikon inspection-objective adapter, CAD report (generated by nikon_adapter.py)", "",
             "| File | Content | Size X × Y × Z (mm) | Volume (cm³) | Mass PETG (g) | Valid |", "|---|---|---|---|---|---|"]

    def rep(wp, fname, what):
        bb = wp.val().BoundingBox()
        v = wp.val().Volume()
        lines.append(f"| {fname} | {what} | {bb.xlen:.1f} × {bb.ylen:.1f} × {bb.zlen:.1f} | {v/1e3:.2f} | "
                     f"{v*N.PETG_DENSITY:.0f} | {wp.val().isValid()} |")

    for fit in ("A", "B", "C", "T"):
        a = adapter(fit)
        fname = f"opt_nikon_adapter_{fit}.stl"
        stl(a, fname)
        what = (f"fit {fit}: radial offset {N.FITS[fit]:.2f} mm" if fit != "T"
                else "fallback: plain Ø24.25 bore, chase with M25 × 0.75 tap; M26 stub fit B")
        rep(a, fname, what)
        if fit == N.DEFAULT_FIT:
            placed = a.translate((0, 0, N.ADP_SEAT_Z))
            cq.exporters.export(placed, str(HERE / "opt_nikon_adapter.step"))
            rep(placed, "opt_nikon_adapter.step", "fit B at assembly position (z from the focal plane)")
    cp = coupon()
    assert cp.val().isValid() and len(cp.solids().vals()) == 3, "coupon"
    stl(cp, "opt_nikon_thread_coupon.stl")
    rep(cp, "opt_nikon_thread_coupon.stl", "rings A, B, C (1, 2, 3 notches)")
    lines += ["", "Heights above the focal plane with the adapter seated in OPT-BODY (mm):", ""]
    lines += [f"* {k.replace('_', ' ')}: {v:.1f}" for k, v in N.derived().items()]
    lines += ["", "Thread data (ISO 60° basic profile, H1 = 0.5413 P):", "",
              f"* female M25 × 0.75: H1 = {h1(N.NIK_THREAD_P):.3f} mm, length {N.F_THREAD_L} mm "
              f"({N.F_THREAD_L / N.NIK_THREAD_P:.1f} turns)",
              f"* male M26 × 0.706: H1 = {h1(N.MIT_THREAD_P):.3f} mm, length {N.MIT_STUB_L} mm "
              f"({N.MIT_STUB_L / N.MIT_THREAD_P:.1f} turns)",
              "* fit offset c moves the whole profile radially (female out, male in): crest/root gap c, "
              "flank gap c·sin 30° = c/2, radial engagement H1 − c"]
    for f, c in N.FITS.items():
        lines.append(f"* fit {f}: c = {c:.2f} → M25 engagement {h1(N.NIK_THREAD_P) - c:.2f} mm "
                     f"({(h1(N.NIK_THREAD_P) - c) / h1(N.NIK_THREAD_P) * 100:.0f} %), flank gap {c/2:.3f} mm")
    (HERE / "nikon_adapter_report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
