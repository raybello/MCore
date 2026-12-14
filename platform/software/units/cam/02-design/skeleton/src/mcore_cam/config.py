"""Parameters of SW-CAM with their sources. All lengths in micrometres (um) in the wafer frame Fw (ICD-03 section 3.1:
origin = wafer centre, -Y toward the primary flat, +Z up) unless the name says otherwise.

A board's ``cam.yaml`` may override any field (``CamConfig.from_dict``); the job record stores the values used (R09).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields


@dataclass(frozen=True)
class ScribeParams:
    line_width_um: float = 5.0        # single-pass width w, PRS-T1S-R06 3-8 um; T1S model 4.3 um at 2 mN, R 2 um
    overlap: float = 0.30             # pass overlap, ADR-0008 / calc C5 (30 %)
    force_mN: float = 2.0             # set-point, PRS-T1S default until PRC-RCP-R02 (R08)
    force_limit_mN: float = 5.0       # M100 L: trip level
    flexure_k_N_per_m: float = 105.5  # PRS-T1S design R03 (k_v)
    speed_mm_s: float = 2.0           # PRS-T1S-R02 window 0.5-5 mm/s
    travel_mm_s: float = 10.0         # fine-stage travel moves (upstream default F 10, ICD-06 6.2)
    hover_um: float = 50.0            # wafer below contact before M100 (design 4.4)
    lift_um: float = 100.0            # wafer below contact between paths (design 4.4)
    force_bw_hz: float = 10.0         # settling bandwidth: PRS-T1S <= 10 Hz (FW-MOT 20 Hz; slower one used)
    seam_overlap_factor: float = 4.0  # paths extend 4 w past a tile seam on each side (R07: >= 2 w)


@dataclass(frozen=True)
class CamConfig:
    # --- field and frames -------------------------------------------------------------------------------------
    field_um: float = 50_000.0                          # SYS-003 patterning field, centred
    place_field_um: tuple[float, float] = (50_000.0, 28_000.0)   # SYS-003, X x Y size in Fw
    place_field_centre_um: tuple[float, float] = (0.0, 11_000.0)  # D1 + ICD-08 nozzle (0,-22) bench + decision 30 (Q4)
    design_origin_um: tuple[float, float] = (0.0, 0.0)  # Fw origin in Gerber/pos coordinates (template aux origin)
    # --- design rules (R01, R12) ------------------------------------------------------------------------------
    min_trace_um: float = 20.0                          # SYS-004
    min_gap_um: float = 20.0                            # SYS-004
    power_trace_um: float = 500.0                       # plan 7.4.3 R01, calc D2 (480 um)
    power_neck_max_len_um: float = 1000.0               # narrower power stubs allowed into small pads (design 4.2)
    power_nets: tuple[str, ...] = ("GND", "VDD")
    dft_ref_prefix: str = "DFT"                         # reference of the ICD-05 pad-array footprint
    dft_clearance_um: float = 50.0                      # ICD-05 5.1
    # --- isolation (R06) --------------------------------------------------------------------------------------
    iso_width_um: float = 20.0                          # channel width W_iso = min gap (SYS-004)
    iso_width_dft_um: float = 50.0                      # ICD-05 5.1 "no other metal within 50 um"
    geom_tol_um: float = 0.02                           # polyline simplification tolerance (R06 budget, calcs B)
    quad_segs: int = 24                                 # arc segments per quarter circle (calcs B)
    # --- fiducials (ICD-05 5.2, 5.5) --------------------------------------------------------------------------
    global_fiducials_um: tuple[tuple[float, float], ...] = (
        (-24_000.0, -24_000.0), (24_000.0, -24_000.0), (24_000.0, 24_000.0), (-24_000.0, 24_000.0))
    global_fid_arm_um: float = 200.0
    global_fid_keepout_um: float = 1000.0
    local_fid_arm_um: float = 100.0
    local_fid_keepout_um: float = 200.0
    fid_line_um: float = 20.0
    # --- tiling (R07) -----------------------------------------------------------------------------------------
    tile_um: float = 4_800.0                            # fine stroke +-3 mm (PRS-FST-R01) minus margin, calcs C
    fine_limit_um: float = 2_500.0                      # max |fine offset| allowed (R07)
    # --- electrical (R03) -------------------------------------------------------------------------------------
    sheet_res_ohm: float = 0.15                         # 3.0e-8 ohm m / 200 nm Au, calc D2
    supply_v: float = 5.0
    drop_limit: float = 0.05                            # R03: 5 % of supply
    # --- dispense (R04, R11) ----------------------------------------------------------------------------------
    dot_um: float = 200.0                               # PRS-T3D-R02 100-300 um
    dot_pitch_factor: float = 1.5                       # dot pitch = 1.5 x dot diameter on large pads
    # --- probe-card keep-outs (ICD-05 5.4) --------------------------------------------------------------------
    probe_keepout_entry_um: float = 3000.0
    probe_keepout_other_um: float = 1000.0
    # --- timing model (R10) -----------------------------------------------------------------------------------
    cmd_time_s: float = 0.002                           # one G-code round trip (UNVERIFIED, ICD-06 6.2 framing)
    coarse_speed_mm_s: float = 10.0                     # PRS-CXY-R06
    coarse_settle_s: float = 0.3                        # PRS-CXY-R06
    tip_life_m: float = 50.0                            # PRS-T1S-R07
    tv1_time_warn_h: float = 2.0                        # risk R17 trigger
    scribe: ScribeParams = field(default_factory=ScribeParams)

    @classmethod
    def from_dict(cls, d: dict | None) -> CamConfig:
        d = dict(d or {})
        sc = ScribeParams(**d.pop("scribe", {}))
        known = {f.name for f in fields(cls)}
        unknown = set(d) - known
        if unknown:
            raise ValueError(f"unknown cam.yaml keys: {sorted(unknown)}")
        conv = {k: (tuple(tuple(x) if isinstance(x, list) else x for x in v) if isinstance(v, list) else v)
                for k, v in d.items()}
        return cls(scribe=sc, **conv)

    def to_dict(self) -> dict:
        return asdict(self)

    def pass_count(self, width_um: float) -> tuple[int, float]:
        """Passes n and pitch p for a channel of `width_um`: n = ceil((W - w)/p_max) + 1, p = (W - w)/(n - 1)."""
        w = self.scribe.line_width_um
        if width_um < w:
            raise ValueError("channel narrower than one scribe line")
        p_max = w * (1.0 - self.scribe.overlap)
        span = width_um - w
        if span <= 1e-9:
            return 1, 0.0
        n = int(-(-span // p_max)) + 1
        return n, span / (n - 1)
