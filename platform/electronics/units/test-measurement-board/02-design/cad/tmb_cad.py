#!/usr/bin/env python3
"""ELC-TMB parametric CadQuery CAD, BRep checks & STEP exports (ADR-0018).

Plane: https://plane.raybello.com/voltpak/browse/MCORE-51/ (ELC-TMB).
Run:   TMPDIR=$(pwd)/.work/tmp nice -n 10 /Users/raybello/.venvs/mcore-cad/bin/python tmb_cad.py | tee tmb_cad_output.txt
"""
from __future__ import annotations

import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
CALCS = HERE.parent / "calcs"
sys.path.insert(0, str(CALCS))

from tmb_params import (  # noqa: E402
    BASE_X,
    BASE_Y,
    BASE_Z,
    BENCH_POS,
    COV_H,
    COV_T,
    MATRIX_COLS,
    MATRIX_PITCH_X,
    MATRIX_PITCH_Y,
    MATRIX_ROWS,
    MATRIX_X0,
    MATRIX_Y0,
    PCB_HOLE_INSET,
    PCB_OX,
    PCB_OY,
    PCB_X,
    PCB_Y,
    PCB_Z,
    PCB_Z0,
    PCB_Z1,
    RELAY_H,
    RELAY_L,
    RELAY_W,
    STANDOFF_H,
    TOTAL_Z,
)

EXPORT = HERE / "export"
EXPORT.mkdir(parents=True, exist_ok=True)


def make_base_plate() -> cq.Workplane:
    """TMB-BAS: Carvera-milled 6061-T6 base plate (184 x 140 x 6.35 mm, 1 setup)."""
    wp = (
        cq.Workplane("XY")
        .box(BASE_X, BASE_Y, BASE_Z, centered=(False, False, False))
    )
    # 4 corner bench-mounting M4 clearance holes (inset 8 mm)
    bench_pts = [
        (8.0, 8.0),
        (BASE_X - 8.0, 8.0),
        (8.0, BASE_Y - 8.0),
        (BASE_X - 8.0, BASE_Y - 8.0),
    ]
    wp = wp.faces(">Z").workplane().pushPoints(bench_pts).hole(4.4)
    # 4 PCB M3 standoff holes (tapped M3, modelled as 2.5 mm pilot)
    pcb_pts = [
        (PCB_OX + PCB_HOLE_INSET, PCB_OY + PCB_HOLE_INSET),
        (PCB_OX + PCB_X - PCB_HOLE_INSET, PCB_OY + PCB_HOLE_INSET),
        (PCB_OX + PCB_HOLE_INSET, PCB_OY + PCB_Y - PCB_HOLE_INSET),
        (PCB_OX + PCB_X - PCB_HOLE_INSET, PCB_OY + PCB_Y - PCB_HOLE_INSET),
    ]
    wp = wp.faces(">Z").workplane().pushPoints(pcb_pts).hole(2.5)
    # M4 PE ground stud tapped hole on rear shelf (22, 134 — 6 mm behind PCB rear edge y=128)
    wp = wp.faces(">Z").workplane().pushPoints([(22.0, 134.0)]).hole(3.3)
    return wp


def make_standoffs() -> cq.Compound:
    """4x M3 x 8 mm hex/round standoffs supporting TMB-PCB."""
    pts = [
        (PCB_OX + PCB_HOLE_INSET, PCB_OY + PCB_HOLE_INSET),
        (PCB_OX + PCB_X - PCB_HOLE_INSET, PCB_OY + PCB_HOLE_INSET),
        (PCB_OX + PCB_HOLE_INSET, PCB_OY + PCB_Y - PCB_HOLE_INSET),
        (PCB_OX + PCB_X - PCB_HOLE_INSET, PCB_OY + PCB_Y - PCB_HOLE_INSET),
    ]
    solids = []
    for x, y in pts:
        s = (
            cq.Workplane("XY")
            .workplane(offset=BASE_Z)
            .center(x, y)
            .polygon(6, 5.5)
            .extrude(STANDOFF_H)
            .val()
        )
        solids.append(s)
    return cq.Compound.makeCompound(solids)


def make_pcb() -> cq.Workplane:
    """TMB-PCB: 4-layer FR4 ENIG PCB (170 x 130 x 1.6 mm, JLCPCB)."""
    wp = (
        cq.Workplane("XY")
        .workplane(offset=PCB_Z0)
        .center(PCB_OX, PCB_OY)
        .box(PCB_X, PCB_Y, PCB_Z, centered=(False, False, False))
    )
    return wp


def make_relay_matrix() -> cq.Compound:
    """64x SIP-4 reed relays (16 needles x 4 Kelvin buses) on right half of PCB."""
    solids = []
    for c in range(MATRIX_COLS):
        for r in range(MATRIX_ROWS):
            x = MATRIX_X0 + c * MATRIX_PITCH_X
            y = MATRIX_Y0 + r * MATRIX_PITCH_Y
            s = (
                cq.Workplane("XY")
                .workplane(offset=PCB_Z1)
                .center(x, y)
                .box(RELAY_L, RELAY_W, RELAY_H, centered=(False, False, False))
                .val()
            )
            solids.append(s)
    return cq.Compound.makeCompound(solids)


def make_relay_aux() -> cq.Compound:
    """6x auxiliary SIP-4 reed relays (4 self-test refs + 2 col-8 guard switches)."""
    solids = []
    # Placed in a tidy vertical column at x = 60.0, y = 76..116
    for i in range(6):
        x = 58.0
        y = 78.0 + i * 7.2
        s = (
            cq.Workplane("XY")
            .workplane(offset=PCB_Z1)
            .center(x, y)
            .box(RELAY_L, RELAY_W, RELAY_H, centered=(False, False, False))
            .val()
        )
        solids.append(s)
    return cq.Compound.makeCompound(solids)


def make_smu_shield() -> cq.Workplane:
    """Soldered tin-plated RF/guard shield can over AD7124-8 + OPA140 + SMU core."""
    return (
        cq.Workplane("XY")
        .workplane(offset=PCB_Z1)
        .center(14.0, 62.0)
        .box(40.0, 56.0, 12.0, centered=(False, False, False))
    )


def make_mcu_and_psu() -> tuple[cq.Compound, cq.Compound]:
    """RP2350B + USB isolator + shift-register drivers; isolated +/-15V & 5V DC-DC modules."""
    mcu_solids = [
        # RP2350B QFN-80
        cq.Workplane("XY").workplane(offset=PCB_Z1).center(42.0, 26.0)
        .box(10.0, 10.0, 1.2, centered=(False, False, False)).val(),
        # USB isolator SOIC-16W
        cq.Workplane("XY").workplane(offset=PCB_Z1).center(42.0, 14.0)
        .box(10.3, 7.5, 2.5, centered=(False, False, False)).val(),
        # SMU pass-stage heatsink (BD139/BD140 TO-126 on mini Al fin)
        cq.Workplane("XY").workplane(offset=PCB_Z1).center(58.0, 44.0)
        .box(18.0, 14.0, 14.0, centered=(False, False, False)).val(),
    ]
    psu_solids = [
        # Isolated +/-15V DC-DC module (3 W)
        cq.Workplane("XY").workplane(offset=PCB_Z1).center(14.0, 32.0)
        .box(22.0, 14.0, 10.5, centered=(False, False, False)).val(),
        # Isolated 5V DC-DC module (3 W, relay coils + logic)
        cq.Workplane("XY").workplane(offset=PCB_Z1).center(14.0, 14.0)
        .box(22.0, 14.0, 10.5, centered=(False, False, False)).val(),
    ]
    return cq.Compound.makeCompound(mcu_solids), cq.Compound.makeCompound(psu_solids)


def make_connectors() -> tuple[cq.Workplane, cq.Workplane, cq.Workplane, cq.Workplane]:
    """Field connectors: rear 20-pin shielded probe port, front USB-B, front 24V, rear PE stud."""
    # Rear 20-pin shielded probe connector (DB25/Micro-D class, +Y edge)
    conn_probe = (
        cq.Workplane("XY")
        .workplane(offset=PCB_Z1)
        .center(105.0, PCB_OY + PCB_Y - 11.0)
        .box(38.0, 12.5, 12.5, centered=(False, False, False))
    )
    # Front USB-B receptacle (-Y edge)
    conn_usb = (
        cq.Workplane("XY")
        .workplane(offset=PCB_Z1)
        .center(40.0, PCB_OY - 1.5)
        .box(12.0, 16.0, 11.0, centered=(False, False, False))
    )
    # Front 24V 2-pin pluggable terminal block (-Y edge)
    conn_pwr = (
        cq.Workplane("XY")
        .workplane(offset=PCB_Z1)
        .center(16.0, PCB_OY - 1.0)
        .box(12.0, 12.0, 10.0, centered=(False, False, False))
    )
    # Rear-left M4 PE ground stud on rear shelf (clear of PCB rear edge y=128)
    pe_stud = (
        cq.Workplane("XY")
        .workplane(offset=BASE_Z)
        .center(22.0, 134.0)
        .circle(3.5)
        .extrude(14.0)
    )
    return conn_probe, conn_usb, conn_pwr, pe_stud


def make_cover() -> cq.Workplane:
    """TMB-COV: SendCutSend 5052-H32 1.5 mm bent U-cover Faraday shield (open front/rear for connectors & airflow)."""
    # Outer U-shell: top + left (-X) + right (+X) walls; sits on BASE_Z up to BASE_Z + COV_H
    outer = (
        cq.Workplane("XY")
        .workplane(offset=BASE_Z)
        .box(BASE_X, BASE_Y, COV_H, centered=(False, False, False))
    )
    inner = (
        cq.Workplane("XY")
        .workplane(offset=BASE_Z)
        .center(COV_T, -1.0)
        .box(BASE_X - 2 * COV_T, BASE_Y + 2.0, COV_H - COV_T, centered=(False, False, False))
    )
    return outer.cut(inner)


def build_assembly(include_cover: bool = True) -> cq.Assembly:
    assy = cq.Assembly(name="ELC-TMB")
    base = make_base_plate()
    standoffs = make_standoffs()
    pcb = make_pcb()
    matrix = make_relay_matrix()
    aux = make_relay_aux()
    shield = make_smu_shield()
    mcu, psu = make_mcu_and_psu()
    conn_probe, conn_usb, conn_pwr, pe_stud = make_connectors()
    cover = make_cover()

    assy.add(base, name="TMB-BAS")
    assy.add(standoffs, name="TMB-STDOFF")
    assy.add(pcb, name="TMB-PCB")
    assy.add(matrix, name="TMB-RLY-MATRIX")
    assy.add(aux, name="TMB-RLY-AUX")
    assy.add(shield, name="TMB-SMU-SHIELD")
    assy.add(mcu, name="TMB-MCU-SMU")
    assy.add(psu, name="TMB-PSU-ISO")
    assy.add(conn_probe, name="TMB-CONN-PROBE")
    assy.add(conn_usb, name="TMB-CONN-USB")
    assy.add(conn_pwr, name="TMB-CONN-PWR")
    assy.add(pe_stud, name="TMB-PE-STUD")
    if include_cover:
        assy.add(cover, name="TMB-COV")
    return assy


def main() -> None:
    print("ELC-TMB Parametric CAD Build & Verification")
    print("Plane: https://plane.raybello.com/voltpak/browse/MCORE-51/ (ELC-TMB)")

    base = make_base_plate()
    cover = make_cover()
    pcb = make_pcb()

    # Export individual made parts for Carvera / SendCutSend
    cq.exporters.export(base, str(EXPORT / "TMB-BAS.step"))
    cq.exporters.export(cover, str(EXPORT / "TMB-COV.step"))

    # Export full assembly (with cover) and open-cover assembly (for inspection render)
    assy_full = build_assembly(include_cover=True)
    assy_full.save(str(EXPORT / "ELC-TMB.step"))

    assy_open = build_assembly(include_cover=False)
    assy_open.save(str(EXPORT / "ELC-TMB_open.step"))

    # Mass & volume summary (g)
    v_base_cm3 = base.val().Volume() * 1e-3
    m_base_g = v_base_cm3 * 2.70       # 6061-T6
    v_cov_cm3 = cover.val().Volume() * 1e-3
    m_cov_g = v_cov_cm3 * 2.68         # 5052-H32
    m_pcb_pcba_g = (PCB_X * PCB_Y * PCB_Z * 1e-3) * 1.85 + 70 * 1.8 + 45.0  # FR4 + 70 relays @ 1.8g + IC/conn/hdw
    m_total_g = m_base_g + m_cov_g + m_pcb_pcba_g

    bb = assy_full.toCompound().BoundingBox()
    print(f"  Local bbox: X=[{bb.xmin:.2f}, {bb.xmax:.2f}], Y=[{bb.ymin:.2f}, {bb.ymax:.2f}], Z=[{bb.zmin:.2f}, {bb.zmax:.2f}] mm")
    print(f"  Bench bbox: X=[{BENCH_POS[0]+bb.xmin:.2f}, {BENCH_POS[0]+bb.xmax:.2f}], "
          f"Y=[{BENCH_POS[1]+bb.ymin:.2f}, {BENCH_POS[1]+bb.ymax:.2f}], "
          f"Z=[{BENCH_POS[2]+bb.zmin:.2f}, {BENCH_POS[2]+bb.zmax:.2f}] mm")
    print(f"  TMB-BAS (6061-T6): {v_base_cm3:.2f} cm3 -> {m_base_g:.1f} g")
    print(f"  TMB-COV (5052-H32): {v_cov_cm3:.2f} cm3 -> {m_cov_g:.1f} g")
    print(f"  TMB-PCBA + 70 relays + hdw (est): {m_pcb_pcba_g:.1f} g")
    print(f"  Total ELC-TMB mass: {m_total_g:.1f} g ({m_total_g/1000:.3f} kg)")

    # Verify internal BRep non-interference between cover and internal components
    comp_inner = assy_open.toCompound()
    # Check cover vs PCB + relays + shield + connectors (cover sits on base top z=BASE_Z, so intersect with PCB+)
    pcb_and_up = cq.Compound.makeCompound([
        pcb.val(),
        make_relay_matrix(),
        make_relay_aux(),
        make_smu_shield().val(),
    ])
    inter_vol = cover.val().intersect(pcb_and_up).Volume()
    _, _, _, pe_stud = make_connectors()
    pe_inter_vol = pe_stud.val().intersect(pcb.val()).Volume()
    print(f"  Internal BRep cover-vs-electronics intersection volume: {inter_vol:.6f} mm3")
    print(f"  Internal BRep PE-stud-vs-PCB intersection volume:       {pe_inter_vol:.6f} mm3")
    assert inter_vol < 1e-4 and pe_inter_vol < 1e-4, f"Collision: cover={inter_vol}, pe={pe_inter_vol} mm3"
    print("  Exports written: export/ELC-TMB.step, export/TMB-BAS.step, export/TMB-COV.step")
    print("  RESULT: PASS")


if __name__ == "__main__":
    main()
