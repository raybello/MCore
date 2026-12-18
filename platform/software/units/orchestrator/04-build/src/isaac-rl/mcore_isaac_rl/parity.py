"""Phase 1 USD build manifest and 100-pose FK parity report schemas and validators.

Plane: [MCORE-263](https://plane.raybello.com/voltpak/browse/MCORE-263/) (SW-ORC)
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REQUIRED_USD_ASSETS: tuple[str, ...] = (
    "mcore_cell.usd",
    "arm_b601dm.usd",
    "arm_wee_fork.usd",
    "wafer_100mm.usd",
    "prs_tools.usd",
)

REQUIRED_ARTICULATIONS: tuple[str, ...] = (
    "CTS-SPN.lid",
    "WET-BNC.lid",
    "CUR-HOT.lid",
    "WET-EXH.shutter",
)

FK_MAX_POS_ERR_MM = 0.10
FK_MAX_ORI_ERR_DEG = 0.05
FK_MIN_SAMPLES = 100


@dataclass(frozen=True)
class UsdBuildManifestSummary:
    """Typed summary of benchmarks/p1_usd_manifest.json."""

    plane_item: str
    mcore_git_sha: str
    transits_geometry_sha256: str
    transits_geometry_hash16: str
    meters_per_unit: float
    up_axis: str
    total_units: int
    cad_units: int
    assets: tuple[str, ...]
    articulations: tuple[str, ...]

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> UsdBuildManifestSummary:
        stage = payload["stage"]
        return cls(
            plane_item=str(payload["plane_item"]),
            mcore_git_sha=str(payload["mcore_git_sha"]),
            transits_geometry_sha256=str(payload["transits_geometry_sha256"]),
            transits_geometry_hash16=str(payload["transits_geometry_hash16"]),
            meters_per_unit=float(stage["meters_per_unit"]),
            up_axis=str(stage["up_axis"]),
            total_units=int(payload["units_summary"]["total_units"]),
            cad_units=int(payload["units_summary"]["cad_units"]),
            assets=tuple(str(k) for k in payload["assets"].keys()),
            articulations=tuple(str(k) for k in payload["articulations"].keys()),
        )

    def meets_phase1_criteria(self) -> bool:
        return (
            self.plane_item == "MCORE-263"
            and abs(self.meters_per_unit - 1.0) < 1e-9
            and self.up_axis == "Z"
            and self.total_units == 30
            and self.cad_units == 30
            and set(REQUIRED_USD_ASSETS).issubset(set(self.assets))
            and set(REQUIRED_ARTICULATIONS).issubset(set(self.articulations))
            and len(self.transits_geometry_sha256) == 64
            and len(self.transits_geometry_hash16) == 16
        )


@dataclass(frozen=True)
class FkParitySummary:
    """Typed summary of benchmarks/p1_fk_parity.json."""

    plane_item: str
    num_poses: int
    passed_poses: int
    max_pos_err_mm: float
    max_ori_err_deg: float
    mechanisms_checked: int
    mechanisms_passed: int
    max_mechanism_pos_err_mm: float
    max_mechanism_ori_err_deg: float
    passed: bool

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> FkParitySummary:
        fk = payload["fk_parity"]
        mech = payload["mechanisms_parity"]
        return cls(
            plane_item=str(payload["plane_item"]),
            num_poses=int(fk["num_poses"]),
            passed_poses=int(fk["passed_poses"]),
            max_pos_err_mm=float(fk["max_pos_err_mm"]),
            max_ori_err_deg=float(fk["max_ori_err_deg"]),
            mechanisms_checked=int(mech["checked"]),
            mechanisms_passed=int(mech["passed"]),
            max_mechanism_pos_err_mm=float(mech["max_pos_err_mm"]),
            max_mechanism_ori_err_deg=float(mech["max_ori_err_deg"]),
            passed=bool(payload["passed"]),
        )

    def meets_phase1_criteria(self) -> bool:
        return (
            self.plane_item == "MCORE-263"
            and self.passed
            and self.num_poses >= FK_MIN_SAMPLES
            and self.passed_poses == self.num_poses
            and self.max_pos_err_mm <= FK_MAX_POS_ERR_MM
            and self.max_ori_err_deg <= FK_MAX_ORI_ERR_DEG
            and self.mechanisms_checked == len(REQUIRED_ARTICULATIONS)
            and self.mechanisms_passed == self.mechanisms_checked
            and self.max_mechanism_pos_err_mm <= FK_MAX_POS_ERR_MM
            and self.max_mechanism_ori_err_deg <= FK_MAX_ORI_ERR_DEG
        )


def default_usd_manifest_path() -> Path:
    return Path(__file__).resolve().parent.parent / "benchmarks" / "p1_usd_manifest.json"


def default_fk_parity_path() -> Path:
    return Path(__file__).resolve().parent.parent / "benchmarks" / "p1_fk_parity.json"


def load_usd_manifest(path: Path | None = None) -> dict[str, Any]:
    target = path or default_usd_manifest_path()
    return json.loads(target.read_text(encoding="utf-8"))


def validate_usd_manifest(payload: dict[str, Any]) -> UsdBuildManifestSummary:
    summary = UsdBuildManifestSummary.from_dict(payload)
    if not summary.meets_phase1_criteria():
        raise ValueError(f"Phase 1 USD manifest failed criteria: {summary}")
    return summary


def load_fk_parity_report(path: Path | None = None) -> dict[str, Any]:
    target = path or default_fk_parity_path()
    return json.loads(target.read_text(encoding="utf-8"))


def validate_fk_parity_report(payload: dict[str, Any]) -> FkParitySummary:
    summary = FkParitySummary.from_dict(payload)
    if not summary.meets_phase1_criteria():
        raise ValueError(f"Phase 1 FK parity report failed criteria: {summary}")
    return summary
