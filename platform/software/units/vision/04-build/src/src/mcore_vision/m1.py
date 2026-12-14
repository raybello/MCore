"""M1 evidence runners (build-plan B3, design.md "M1 evidence plan"): the procedures the owner runs on the
bench, each returning a result object and writing a JSON record (SW-VIS-R12). They take a `Camera` and a
`Stage`, so the same code runs on the simulator (`sim_rig`, CI and the plots in 04-build/img) and on the
Basler with SW-ORC's G-code stage driver (ICD-06 section 6.2).

Command line (simulator; the hardware entry point needs SW-ORC's stage driver, passed as --stage module:factory):
    python -m mcore_vision.m1 tracking --sim --out run/
    python -m mcore_vision.m1 drift --sim --minutes 60 --out run/
"""
from __future__ import annotations

import argparse
import importlib
import json
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from . import synth
from .autofocus import autofocus
from .calibration import CameraCalibration
from .camera import SimCamera
from .fiducial import CrossSpec
from .stage import SimStage
from .timeseries import DriftReport, drift_log, drift_report
from .tracker import Tracker, TrackingNoise, tracking_noise
from .types import save_png16

ROI_TRACK = (1224 - 256, 1024 - 256, 512, 512)  # tracking ROI (design R07: Mono12p full frame exceeds USB3)


def f1_spec(optics: synth.Optics) -> CrossSpec:
    """ICD-05 section 5.2 local fiducial: 100 um cross, 20 um line (also the chuck fiducial size used at M1)."""
    return CrossSpec.from_um(100, 20, optics.um_per_px, sigma_um=optics.sigma_um())


def nominal_calibration(optics: synth.Optics, serial: str = "SIM-0001") -> CameraCalibration:
    return CameraCalibration(serial, optics.um_per_px, optics.um_per_px * optics.aspect, optics.theta_rad,
                             optics.flip_v, optics.axis_px())


@dataclass
class SimRig:
    camera: SimCamera
    stage: SimStage
    optics: synth.Optics
    clock: list[float]


def sim_rig(vibration_um: float = 0.1, drift_um_per_s: tuple[float, float] = (0.0, 0.0), seed: int = 0,
            roi: tuple[int, int, int, int] = ROI_TRACK, noise: bool = True) -> SimRig:
    """Simulated bench: F1 cross on the chuck, PRS-OPT optics and photon budget, coarse stage with the PRS-CXY
    numbers (5 um 3 sigma repeat, 50 nm encoder noise), white vibration at the SYS-014 limit by default."""
    clock = [0.0]
    optics = synth.Optics(theta_rad=3e-3)
    stage = SimStage(repeat_um=1.67, enc_noise_um=0.05, drift_um_per_s=drift_um_per_s, clock=clock,
                     rng=np.random.default_rng(seed))
    cam = SimCamera(synth.Scene(synth.cross(0, 0, 100, 20)), stage, optics, synth.Noise() if noise else None, roi,
                    vibration_um=vibration_um, seed=seed)
    return SimRig(cam, stage, optics, clock)


def _write(out: Path | None, name: str, record: dict[str, Any]) -> None:
    if out is not None:
        out.mkdir(parents=True, exist_ok=True)
        (out / f"{name}.json").write_text(json.dumps(record, indent=2, default=float))


def run_tracking(tracker: Tracker, n_means: int = 30, frames: int = 25, out: Path | None = None) -> TrackingNoise:
    """R02 / PRS-OPT-R07: static chuck fiducial, 30 x 25-frame means, RMS per axis <= 20 nm."""
    res = tracking_noise(tracker, n_means, frames)
    _write(out, "tracking", {"rms_um": res.rms_um, "single_frame_rms_um": res.single_frame_rms_um,
                             "n_means": n_means, "frames": frames, "passed": res.passed,
                             "means_um": res.means_um.tolist(), "calibration_id": getattr(tracker.calib, "id", "")})
    return res


def run_drift(tracker: Tracker, stage, clock: Callable[[], float], wait: Callable[[float], None],
              duration_s: float = 3600.0, interval_s: float = 1.0, frames: int = 5, out: Path | None = None,
              temperature: Callable[[], float] | None = None, image_every_s: float = 60.0) -> DriftReport:
    """R08 / SYS-013: 60 min log of a static fiducial at 1 Hz (after the 60 min warm-up, which the operator
    waits out before starting), CSV row per sample written as it goes, one 16-bit PNG per minute, then the
    peak-to-peak in every 10 min window. Positions are stage um through the calibration."""
    imgs = (out / "drift_png") if out is not None else None
    if imgs is not None:
        imgs.mkdir(parents=True, exist_ok=True)
    last_png = [-np.inf]
    t0 = clock()

    def measure() -> tuple[float, float]:
        x, y, _ = stage.position()
        m = tracker.measure((x, y), frames)
        t = clock() - t0
        if imgs is not None and t - last_png[0] >= image_every_s:
            save_png16(imgs / f"t{t:07.1f}s.png", tracker.camera.grab(1)[0].data)
            last_png[0] = t
        if "x_um" in m.values:
            return m.values["x_um"], m.values["y_um"]
        return m.values["u_px"], m.values["v_px"]  # pragma: no cover - drift without calibration is px

    csv = (out / "drift.csv") if out is not None else None
    if out is not None:
        out.mkdir(parents=True, exist_ok=True)
    t, x, y = drift_log(measure, clock, wait, duration_s, interval_s, csv, temperature)
    rep = drift_report(t, x, y)
    _write(out, "drift", {"duration_s": rep.duration_s, "n": rep.n, "worst_window_um": rep.worst_window_um,
                          "pp_um_per_window": rep.pp_um_per_window.tolist(), "slope_um_per_10min":
                          rep.slope_um_per_10min, "limit_um": rep.limit_um, "passed": rep.passed})
    return rep


def run_autofocus(camera, stage, z_center: float = 0.0, runs: int = 30, offsets_um: np.ndarray | None = None,
                  frame_s: float = 1 / 75.0, settle_s: float = 0.030, out: Path | None = None) -> dict[str, Any]:
    """R04: 30 autofocus runs from random starting offsets within +-30 um; repeat (3 sigma) and time. On the
    bench the true focus is unknown, so the repeat is the 3 sigma of the reported best Z (design target
    0.54 um 3 sigma, 1.73 s, calcs section 5)."""
    rng = np.random.default_rng(0)
    offs = rng.uniform(-30, 30, runs) if offsets_um is None else np.asarray(offsets_um, float)
    zs, ts = [], []
    for o in offs:
        stage.move_to(z=z_center + o)
        r = autofocus(camera, stage, z_center + o)
        zs.append(r.z_best)
        ts.append(r.time_s(frame_s, settle_s))
    rec = {"z_best_um": zs, "time_s": ts, "repeat_3sigma_um": float(3 * np.std(zs, ddof=1)),
           "time_max_s": float(max(ts)), "passed": bool(3 * np.std(zs, ddof=1) <= 1.0 and max(ts) <= 5.0)}
    _write(out, "autofocus", rec)
    return rec


class _Clock:
    """Wall clock for the bench; the simulator uses its virtual clock instead."""

    def __call__(self) -> float:  # pragma: no cover - real time
        return time.monotonic()

    @staticmethod
    def wait(s: float) -> None:  # pragma: no cover - real time
        time.sleep(s)


def _load_factory(spec: str) -> Callable[..., Any]:
    mod, _, fn = spec.partition(":")
    return getattr(importlib.import_module(mod), fn)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m mcore_vision.m1", description=__doc__.split("\n")[0])
    ap.add_argument("procedure", choices=("tracking", "drift", "autofocus"))
    ap.add_argument("--sim", action="store_true", help="run on the simulated bench")
    ap.add_argument("--rig", help="module:factory returning (camera, stage, calibration) for the bench")
    ap.add_argument("--out", type=Path, default=Path("m1-run"))
    ap.add_argument("--minutes", type=float, default=60.0, help="drift log length")
    ap.add_argument("--means", type=int, default=30, help="tracking: number of 25-frame means")
    ap.add_argument("--runs", type=int, default=30, help="autofocus runs")
    a = ap.parse_args(argv)
    if a.sim:
        rig = sim_rig(drift_um_per_s=(1e-4, -5e-5))
        cam, stage, cal = rig.camera, rig.stage, nominal_calibration(rig.optics)
        clock: Callable[[], float] = lambda: rig.clock[0]  # noqa: E731

        def wait(s: float) -> None:
            rig.clock[0] += s
    elif a.rig:  # pragma: no cover - needs the bench
        cam, stage, cal = _load_factory(a.rig)()
        clock, wait = _Clock(), _Clock.wait
    else:
        ap.error("give --sim or --rig module:factory")
    optics = synth.Optics(um_per_px=cal.um_per_px_u)
    tr = Tracker(cam, f1_spec(optics), cal)
    if a.procedure == "tracking":
        r = run_tracking(tr, a.means, 25, a.out)
        print(f"tracking RMS of 25-frame means: x {r.rms_um[0] * 1e3:.1f} nm, y {r.rms_um[1] * 1e3:.1f} nm "
              f"(<= 20 nm: {'PASS' if r.passed else 'FAIL'})")
    elif a.procedure == "drift":
        d = run_drift(tr, stage, clock, wait, a.minutes * 60.0, out=a.out)
        print(f"drift worst 10 min window {d.worst_window_um:.3f} um (<= 1 um: {'PASS' if d.passed else 'FAIL'})")
    else:
        rec = run_autofocus(cam, stage, runs=a.runs, out=a.out)
        print(f"autofocus repeat {rec['repeat_3sigma_um']:.2f} um 3 sigma, max {rec['time_max_s']:.2f} s")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
