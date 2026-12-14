"""End-to-end: inputs -> DRC -> scribe / dispense / placement / probe jobs -> job record (R09) and program (R08)."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import yaml

from . import __version__
from .board import Board, build_board
from .config import CamConfig
from .drc import errors, run_drc
from .gcode import Machine, render, validate
from .isolation import fiducial_passes, isolation_passes
from .jobs import dft_map, dispense_dots, placement_list
from .resistance import drop_check
from .scribe import ScribeJob, build_scribe_job, checks


class DrcError(RuntimeError):
    pass


@dataclass
class CamResult:
    board: Board
    cfg: CamConfig
    drc: list
    scribe: ScribeJob
    record: dict
    program: str


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def run(name: str, copper: str, paste: str = "", pos: str = "", extra: dict | None = None,
        cfg: CamConfig | None = None, machine: Machine | None = None, include_global_fiducials: bool = True,
        force: bool = False) -> CamResult:
    extra = dict(extra or {})
    cfg = cfg or CamConfig.from_dict(extra.get("cam"))
    board = build_board(name, copper, paste or None, pos or None, extra, cfg)
    findings = run_drc(board, cfg)
    if errors(findings) and not force:
        raise DrcError("; ".join(f"{f.rule} {f.text}" for f in errors(findings)))
    paths = isolation_passes(board, cfg) + fiducial_passes(board, cfg, include_global_fiducials)
    job = build_scribe_job(paths, cfg)
    msgs = checks(job, cfg, is_tv1=name.upper().startswith("TV-1"))
    if any(m.startswith("error") for m in msgs) and not force:
        raise DrcError("; ".join(msgs))
    program = render(job, cfg, machine or Machine(), header=[f"SW-CAM {__version__} job {name}"])
    bad = validate(program)
    if bad:
        raise DrcError(f"program uses codes outside ICD-06: {bad[:3]}")
    record = {
        "schema": "mcore.cam_job/1",
        "sw_cam_version": __version__,
        "board": name,
        "inputs_sha256": {"copper": sha256(copper), "paste": sha256(paste or ""), "pos": sha256(pos or ""),
                          "extra": sha256(json.dumps(extra, sort_keys=True))},
        "config": cfg.to_dict(),
        "drc": [{"rule": f.rule, "severity": f.severity, "where_um": [round(f.where[0], 1), round(f.where[1], 1)],
                 "text": f.text} for f in findings],
        "checks": msgs,
        "resistance": drop_check(board, cfg),
        "scribe": {"grid_offset_um": [round(v, 1) for v in job.grid_offset], **job.stats,
                   "program_sha256": sha256(program), "program_lines": program.count("\n")},
        "dispense": dispense_dots(board, cfg),
        "placement": placement_list(board, cfg),
        "dft_map": dft_map(board, cfg),
    }
    return CamResult(board, cfg, findings, job, record, program)


def write(result: CamResult, outdir: str | Path) -> dict[str, Path]:
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    files = {"job": out / "job.yaml", "program": out / "scribe.gcode", "dft_map": out / "dft_map.yaml"}
    files["job"].write_text(yaml.safe_dump(_plain(result.record), sort_keys=False))
    files["program"].write_text(result.program)
    files["dft_map"].write_text(yaml.safe_dump(_plain(result.record["dft_map"]), sort_keys=False))
    return files


def _plain(o):
    if isinstance(o, dict):
        return {str(k): _plain(v) for k, v in o.items()}
    if isinstance(o, list | tuple):
        return [_plain(v) for v in o]
    if hasattr(o, "item"):
        return o.item()
    return o
