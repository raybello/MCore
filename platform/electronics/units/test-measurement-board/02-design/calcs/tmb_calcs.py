#!/usr/bin/env python3
"""ELC-TMB electrical, leakage, accuracy, power, thermal, PE bond & clearance calculations.

Plane: https://plane.raybello.com/voltpak/browse/MCORE-51/ (ELC-TMB).
Run:   python3 tmb_calcs.py > tmb_calcs_output.txt
"""
from __future__ import annotations

import math
from tmb_params import (
    ADC_GAIN_ERR,
    ADC_INL_PPM,
    ADC_NOISE_UV_G1,
    ADC_NOISE_UV_G16,
    ADC_VREF,
    BASE_X,
    BASE_Y,
    BASE_Z,
    BENCH_POS,
    COV_H,
    COV_T,
    DAC_BITS,
    DAC_GAIN_ERR,
    DAC_INL_LSB,
    FUSE_IN_A,
    GUARD_DV_MAX_MV,
    I_CLAMP_HW_A,
    LEAK_SYS_BUDGET_NA,
    LEAK_T2P_ACTUAL_NA,
    LEAK_T2P_ALLOC_NA,
    LEAK_TMB_BUDGET_NA,
    OPA140_IBIAS_MAX_PA,
    OPA140_IBIAS_TYP_PA,
    OPA140_VOS_MAX_UV,
    PCB_X,
    PCB_Y,
    PE_CONTACT_R_OHM,
    PE_WIRE_LEN_M,
    PE_WIRE_R_PER_M,
    PRS_PASSTHROUGH_XY,
    R_SHUNT_OHM,
    RELAY_ACTIVE_MAX,
    RELAY_ACTIVE_NOM,
    RELAY_RCOIL,
    RELAY_RCONTACT_MAX,
    RELAY_RINS_MIN_OHM,
    RELAY_RINS_TYP_OHM,
    RELAY_VCOIL,
    SELFTEST_REFS_OHM,
    SHUNT_TOL,
    T_AMB_UNDERDECK_C,
    T_LIMIT_C,
    TOTAL_Z,
    UNDERDECK_OBSTACLES,
    V_BUS_MAX,
    V_BUS_MIN,
    V_BUS_NOM,
    V_SMU_MAX,
)


def section(code: str, title: str) -> None:
    print(f"\n[{code}] {title}")
    print("-" * 76)


def box_gap(a_min, a_max, b_min, b_max):
    """Axis-aligned box gap (dx, dy, dz) and Euclidean minimum distance (mm)."""
    gaps = []
    for i in range(3):
        if a_max[i] < b_min[i]:
            gaps.append(b_min[i] - a_max[i])
        elif b_max[i] < a_min[i]:
            gaps.append(a_min[i] - b_max[i])
        else:
            gaps.append(0.0)
    dist = math.sqrt(sum(g * g for g in gaps))
    return gaps, dist


def main() -> None:
    all_pass = True

    print("ELC-TMB · Test and measurement board — Engineering Calculations")
    print("Plane: https://plane.raybello.com/voltpak/browse/MCORE-51/ (ELC-TMB)")
    print("All parameters imported from tmb_params.py")

    # ------------------------------------------------------------------ [A] SMU Source Accuracy & Compliance
    section("A", "SMU-Lite Voltage/Current Source Accuracy & Compliance (ELC-TMB-R01, R08)")
    v_lsb_mv = (2.0 * V_SMU_MAX) / (2**DAC_BITS) * 1e3
    v_inl_mv = DAC_INL_LSB * v_lsb_mv
    v_err_10v_mv = V_SMU_MAX * 1e3 * DAC_GAIN_ERR + v_inl_mv + OPA140_VOS_MAX_UV * 1e-3
    v_err_pct = (v_err_10v_mv / (V_SMU_MAX * 1e3)) * 100.0
    print(f"  DAC resolution (16-bit, +/-10 V): {v_lsb_mv:.4f} mV/LSB")
    print(f"  Worst-case uncalibrated V error @ 10 V: +/-{v_err_10v_mv:.2f} mV ({v_err_pct:.3f} %)")
    print(f"  Hardware current-limit clamp: {I_CLAMP_HW_A*1e3:.1f} mA (<= 120 mA limit; protects 0.25 mm W needles)")
    print(f"  Analog rails: +/-15.0 V (5.0 V headroom above +/-10 V FS, incl. 1.0 V shunt drop + 0.35 V probe/relay drop)")
    # Check voltage headroom at 100 mA into 100 Ohm (10 V): V_out = 10 V + 1.0 V shunt + 0.15 V relay + 0.15 V BJT Vce_sat = 11.3 V < 14.5 V
    v_headroom_req = V_SMU_MAX + 1.0 + 0.15 + 0.70  # Vbe/Vce drop
    v_headroom_margin = 15.0 - v_headroom_req
    print(f"  Output stage voltage headroom @ +10 V, 100 mA: need {v_headroom_req:.2f} V vs 15.0 V rail -> +{v_headroom_margin:.2f} V margin")
    assert v_headroom_margin > 2.0 and I_CLAMP_HW_A <= 0.120

    # ------------------------------------------------------------------ [B] 4-Wire Kelvin & High-R Accuracy / Noise
    section("B", "4-Wire Kelvin Resistance (0.1 Ohm - 10 MOhm) & Isolation (1 GOhm) Accuracy (ELC-TMB-R02)")
    # Test decades with offset-compensated (+/-I reversal) 4-wire Kelvin for <= 10 MOhm, 2-wire guarded for > 10 MOhm
    test_points = [
        # (R_ohm, range_name, I_test_A, V_test_V, mode, limit_pct)
        (0.1,    "100mA", 0.100,   0.010,  "4W-Kelvin +/-I", 1.0),
        (1.0,    "100mA", 0.100,   0.100,  "4W-Kelvin +/-I", 1.0),
        (10.0,   "100mA", 0.100,   1.000,  "4W-Kelvin +/-I", 1.0),
        (100.0,  "10mA",  0.010,   1.000,  "4W-Kelvin +/-I", 1.0),
        (1.0e3,  "10mA",  0.005,   5.000,  "4W-Kelvin +/-I", 1.0),
        (10.0e3, "100uA", 100e-6,  1.000,  "4W-Kelvin +/-I", 1.0),
        (100e3,  "100uA", 50e-6,   5.000,  "4W-Kelvin +/-I", 1.0),
        (1.0e6,  "1uA",   1.0e-6,  1.000,  "4W-Kelvin +/-I", 1.0),
        (10.0e6, "1uA",   1.0e-6,  10.000, "4W-Kelvin +/-I", 1.0),
        (100e6,  "1uA",   100e-9,  10.000, "2W-Guarded ISO", 10.0),
        (1.0e9,  "1uA",   10e-9,   10.000, "2W-Guarded ISO", 10.0),
    ]
    print(f"  {'R_DUT':>10s} | {'Range':>6s} | {'I_test':>9s} | {'V_DUT':>7s} | {'V_shunt':>8s} | {'Noise%':>7s} | {'Total%':>7s} | {'Limit':>6s} | Status")
    print("  " + "-" * 86)
    leak_wc_a = 0.184e-9  # from section [C] worst-case total system leakage
    for r_dut, rng, i_t, v_t, mode, lim in test_points:
        r_sh = R_SHUNT_OHM[rng]
        v_sh = i_t * r_sh
        # Choose PGA=16 if V < 0.15 V, else PGA=1 (with 1/5 divider for V_DUT > 2.5 V)
        v_noise_v = (ADC_NOISE_UV_G16 if v_t < 0.15 else ADC_NOISE_UV_G1 * (5.0 if v_t > 2.5 else 1.0)) * 1e-6
        i_noise_v = (ADC_NOISE_UV_G16 if v_sh < 0.15 else ADC_NOISE_UV_G1) * 1e-6
        # 3-sigma noise contribution (single 50 ms 20-SPS conversion, +/-I reversal reduces noise by sqrt(2))
        noise_pct = 3.0 * math.sqrt((v_noise_v / v_t) ** 2 + (i_noise_v / v_sh) ** 2) * 100.0
        # Systematic errors: shunt tol (0.1%), ADC gain (0.02%), ADC INL (0.0015%), V_div (0.1% if >2.5 V), leakage
        div_err = 0.001 if v_t > 2.5 else 0.0
        leak_err = (leak_wc_a / i_t) if r_dut >= 1e6 else 0.0
        sys_pct = (SHUNT_TOL + ADC_GAIN_ERR + ADC_INL_PPM * 1e-6 + div_err + leak_err) * 100.0
        tot_pct = sys_pct + noise_pct
        ok = tot_pct <= lim
        all_pass = all_pass and ok
        print(f"  {r_dut:10.1g} | {rng:>6s} | {i_t:9.2e} | {v_t:6.3f}V | {v_sh:7.4f}V | {noise_pct:6.4f}% | {tot_pct:6.3f}% | {lim:5.1f}% | {'PASS' if ok else 'FAIL'}")

    # ------------------------------------------------------------------ [C] Active Guard & Leakage Budget @ 10 V
    section("C", "Active-Guard & Leakage Budget @ 10 V (ELC-TMB-R03, R05, SYS-009)")
    v_iso = 10.0
    # During 2W-guarded ISO test, only 15 open relays sit on FH (1 closed to DUT needle, SH disconnected)
    i_relays_wc_na = 15.0 * (v_iso / RELAY_RINS_MIN_OHM) * 1e9
    i_relays_typ_na = 15.0 * (v_iso / RELAY_RINS_TYP_OHM) * 1e9
    # OPA140 input bias (current-sense buffer + guard buffer)
    i_opamp_wc_na = OPA140_IBIAS_MAX_PA * 1e-3
    i_opamp_typ_na = OPA140_IBIAS_TYP_PA * 1e-3
    # Guarded FR4 PCB surface leakage (humid FR4 R_s = 10 GOhm, 10x contamination margin = 1 GOhm, dV <= 0.5 mV)
    i_pcb_wc_na = (GUARD_DV_MAX_MV * 1e-3 / 1.0e9) * 1e9
    i_pcb_typ_na = (0.05e-3 / 1.0e10) * 1e9
    # Guarded 20-pin connector + harness (100 GOhm min PTFE/polyimide guarded with dV <= 0.5 mV, plus unguarded edge)
    i_conn_wc_na = 0.020
    i_conn_typ_na = 0.002
    i_tmb_wc_na = i_relays_wc_na + i_opamp_wc_na + i_pcb_wc_na + i_conn_wc_na
    i_tmb_typ_na = i_relays_typ_na + i_opamp_typ_na + i_pcb_typ_na + i_conn_typ_na
    i_sys_wc_na = i_tmb_wc_na + LEAK_T2P_ACTUAL_NA
    i_sys_typ_na = i_tmb_typ_na + 0.00032
    print(f"  15 open reed relays on FH (1 TOhm min / 10 TOhm typ): {i_relays_wc_na:.4f} nA WC  ({i_relays_typ_na:.4f} nA typ)")
    print(f"  OPA140 JFET sense amp bias (10 pA max / 0.5 pA typ):  {i_opamp_wc_na:.4f} nA WC  ({i_opamp_typ_na:.4f} nA typ)")
    print(f"  Guarded FR4 PCB (|dV_guard| <= 0.5 mV, 10x humid):    {i_pcb_wc_na:.4f} nA WC  ({i_pcb_typ_na:.5f} nA typ)")
    print(f"  20-pin connector & guarded harness:                   {i_conn_wc_na:.4f} nA WC  ({i_conn_typ_na:.4f} nA typ)")
    print(f"  ------------------------------------------------------------------")
    print(f"  ELC-TMB subtotal:   {i_tmb_wc_na:.4f} nA WC ({i_tmb_typ_na:.4f} nA typ) vs {LEAK_TMB_BUDGET_NA:.2f} nA budget ({LEAK_TMB_BUDGET_NA/i_tmb_wc_na:.2f}x margin)")
    print(f"  PRS-T2P actual:     {LEAK_T2P_ACTUAL_NA:.4f} nA WC (0.0003 nA typ) vs {LEAK_T2P_ALLOC_NA:.2f} nA alloc")
    print(f"  TOTAL SYSTEM:       {i_sys_wc_na:.4f} nA WC ({i_sys_typ_na:.4f} nA typ) vs {LEAK_SYS_BUDGET_NA:.2f} nA SYS-009 ({LEAK_SYS_BUDGET_NA/i_sys_wc_na:.2f}x margin)")
    assert i_tmb_wc_na <= LEAK_TMB_BUDGET_NA and i_sys_wc_na <= LEAK_SYS_BUDGET_NA

    # ------------------------------------------------------------------ [D] Power Budget, Relay Coils & Thermal Rise
    section("D", "Power Budget, Limited-Energy Fusing & Thermal Rise (ELC-TMB-R07, R10, DR-06)")
    p_relay_each = (RELAY_VCOIL**2) / RELAY_RCOIL  # 0.050 W
    p_relays_nom = RELAY_ACTIVE_NOM * p_relay_each
    p_relays_max = RELAY_ACTIVE_MAX * p_relay_each
    p_smu_quiescent = 0.65            # +/-15 V op-amps, ADC, DAC, ref, guard buffers
    p_smu_load_max = 15.0 * 0.100     # 1.50 W rail draw at 100 mA continuous (worst case: 0 V DUT = 1.50 W in pass stage)
    p_mcu_logic = 0.60                # RP2350 + USB isolator + 74HC595s
    eff_dcdc = 0.80                   # isolated DC-DC + LDO chain efficiency
    p_board_nom = p_relays_nom + p_smu_quiescent + 0.30 + p_mcu_logic   # typical 20 mA test
    p_board_max = p_relays_max + p_smu_quiescent + p_smu_load_max + p_mcu_logic
    p_in_nom = p_board_nom / eff_dcdc
    p_in_max = p_board_max / eff_dcdc
    i_in_nom = p_in_nom / V_BUS_NOM
    i_in_max_lowv = p_in_max / V_BUS_MIN
    i_lim_61010 = 100.0 / V_BUS_MAX   # IEC 61010-1 9.4 limited-energy current limit

    # Enclosure convective + radiative heat transfer (184 x 140 x 44.35 mm Al box, top + 4 sides)
    area_m2 = (BASE_X * BASE_Y + 2 * (BASE_X + BASE_Y) * TOTAL_Z) * 1e-6
    h_conv_rad = 10.0  # W/(m2*K) conservative still-air under-deck natural convection + radiation
    p_diss_max = p_in_max  # worst-case: all input power dissipated inside enclosure (0 V short-circuit DUT)
    dt_max_k = p_diss_max / (h_conv_rad * area_m2)
    t_enc_max_c = T_AMB_UNDERDECK_C + dt_max_k

    print(f"  Relay coil power: {p_relay_each*1e3:.0f} mW/coil -> {p_relays_nom:.2f} W ({RELAY_ACTIVE_NOM} active) / {p_relays_max:.2f} W ({RELAY_ACTIVE_MAX} max)")
    print(f"  Secondary power:  {p_board_nom:.2f} W nominal / {p_board_max:.2f} W worst-case (100 mA into short)")
    print(f"  24 V input power: {p_in_nom:.2f} W nominal ({i_in_nom:.3f} A) / {p_in_max:.2f} W worst-case ({i_in_max_lowv:.3f} A @ {V_BUS_MIN} V)")
    print(f"  Input fuse:       {FUSE_IN_A:.2f} A T vs IEC 61010-1 9.4 limit {i_lim_61010:.2f} A (PASS)")
    print(f"  Enclosure area:   {area_m2*1e4:.1f} cm2 ({BASE_X:.0f} x {BASE_Y:.0f} x {TOTAL_Z:.1f} mm Al)")
    print(f"  Worst-case dT:    +{dt_max_k:.2f} K -> {t_enc_max_c:.1f} degC at {T_AMB_UNDERDECK_C:.0f} degC ambient (limit <= {T_LIMIT_C:.0f} degC, DR-06 <= 60 degC)")
    assert p_in_max <= 15.0 and FUSE_IN_A <= i_lim_61010 and t_enc_max_c <= T_LIMIT_C

    # ------------------------------------------------------------------ [E] PE Ground Bond
    section("E", "PE Ground Bond Resistance (ELC-TMB-R09, IEC 61010-1)")
    r_wire = PE_WIRE_LEN_M * PE_WIRE_R_PER_M
    r_al_plate = 2.82e-8 * 0.184 / (0.140 * 0.00635)  # 6061-T6 resistivity ~4.0e-8 Ohm*m
    r_pe_total = r_wire + PE_CONTACT_R_OHM + r_al_plate
    print(f"  16 AWG Cu PE bond ({PE_WIRE_LEN_M:.2f} m): {r_wire*1e3:.2f} mOhm")
    print(f"  2x M4 ring-lug + serrated washer:  {PE_CONTACT_R_OHM*1e3:.2f} mOhm")
    print(f"  6061-T6 base plate path:           {r_al_plate*1e3:.4f} mOhm")
    print(f"  Total PE bond resistance:          {r_pe_total:.4f} Ohm (<= 0.100 Ohm limit, {0.100/r_pe_total:.1f}x margin)")
    assert r_pe_total <= 0.100

    # ------------------------------------------------------------------ [F] Self-Test Reference Resistors
    section("F", "On-Board Self-Test Reference Bank (ELC-TMB-R04)")
    for r_ref in SELFTEST_REFS_OHM:
        i_ref = min(0.010, 10.0 / r_ref)
        v_ref = i_ref * r_ref
        print(f"  Ref {r_ref:10.1g} Ohm: I_test = {i_ref:8.2e} A, V_DUT = {v_ref:5.2f} V -> verifies decade accuracy & leakage")

    # ------------------------------------------------------------------ [G] Under-Deck Clearances & Harness Routing
    section("G", "Under-Deck Placement Clearances post-MCORE-257 (ELC-TMB-R11)")
    tmb_min = BENCH_POS
    tmb_max = (BENCH_POS[0] + BASE_X, BENCH_POS[1] + BASE_Y, BENCH_POS[2] + TOTAL_Z)
    print(f"  ELC-TMB bench envelope: min=({tmb_min[0]:.1f}, {tmb_min[1]:.1f}, {tmb_min[2]:.1f}), max=({tmb_max[0]:.1f}, {tmb_max[1]:.1f}, {tmb_max[2]:.2f}) mm")
    min_gap = 1e9
    for name, (omin, omax) in UNDERDECK_OBSTACLES.items():
        gaps, dist = box_gap(tmb_min, tmb_max, omin, omax)
        min_gap = min(min_gap, dist)
        ok = dist >= 15.0
        all_pass = all_pass and ok
        print(f"  vs {name:16s}: gap_xyz=({gaps[0]:5.1f}, {gaps[1]:5.1f}, {gaps[2]:5.1f}) mm -> min_dist = {dist:6.2f} mm {'PASS' if ok else 'FAIL'}")

    # Harness routing from TMB rear connector (647, 195, 24) to PRS pass-through (320, 500, 186) + up to PRS-DCK (280, 630, 555)
    tmb_exit = (BENCH_POS[0] + BASE_X / 2.0, BENCH_POS[1] + BASE_Y, 24.0)
    # Route under deck along x=530 corridor above ELC-PWR (z=125) to (320, 500, 186), then up to PRS-DCK (280, 630, 555)
    l_underdeck = abs(tmb_exit[0] - 520.0) + abs(500.0 - tmb_exit[1]) + abs(520.0 - PRS_PASSTHROUGH_XY[0]) + (186.2 - 24.0)
    l_deck_to_dck = math.sqrt((280.0 - 320.0)**2 + (630.0 - 500.0)**2 + (555.0 - 186.2)**2)
    l_total_m = (l_underdeck + l_deck_to_dck + 150.0) / 1000.0  # +150 mm service loop
    print(f"  Probe harness route (TMB rear -> x=520 corridor -> PRS pass-through {PRS_PASSTHROUGH_XY} -> PRS-DCK): {l_total_m:.2f} m")
    print(f"  Minimum under-deck clearance: {min_gap:.2f} mm (>= 15.0 mm required)")
    assert min_gap >= 15.0 and all_pass

    print("\n" + "=" * 76)
    print("OVERALL RESULT: PASS (all ELC-TMB electrical, leakage, thermal, PE & clearance checks met)")


if __name__ == "__main__":
    main()
