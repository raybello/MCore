#!/usr/bin/env python3
"""PRS-T1S rev B (side slide-in dock): the 02-design calcs (../../02-design/calcs/t1s_calcs.py) re-run unchanged with
the rev B flexure of t1s_cad_rev_b.py: blades 0.05 x 6 mm, free length 15 mm (column behind the dock pad).

    /Users/raybello/.venvs/mcore-cad/bin/python t1s_rev_b_calcs.py > t1s_rev_b_calcs_output.txt
"""
import os
import runpy
import sys

CALCS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "02-design", "calcs")
sys.path.insert(0, CALCS)
import t1s_params as P  # noqa: E402

P.BLADE_T = 0.05     # 0.002 in 301 full-hard shim (COTS)
P.BLADE_L = 15.0     # fixed clamp edge y -30 (column y -38...-30) to the moving block at y -15
P.BLADE_Y0 = -30.0
print("PRS-T1S rev B calcs: t1s_calcs.py with BLADE_T = 0.05, BLADE_L = 15.0 (generated, do not edit by hand)")
runpy.run_path(os.path.join(CALCS, "t1s_calcs.py"), run_name="__main__")
