"""Environment & workstation diagnostics (``mcore-rl doctor``).

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Verifies every prerequisite before a long training or gating run:
1. Preset Python environments (``C:\\venvs\\mcore-isaac``, ``C:\\venvs\\mcore-orc``, WSL ``~/venvs/mcore-twin``)
   and ``requirements-lock.txt`` hash.
2. GPU 0 via ``nvidia-smi --query-gpu`` (never bare ``nvidia-smi``).
3. WSL native twin build stamp (``tools/rbpc_twin_check.py native``) AND actual imported module path
   (warns if stale ``~/build/p4/site`` exists and asserts it is NOT imported).
4. SW-ORC / ``mcore_isaac_rl`` checkout hygiene (``tools/rbpc_twin_check.py orc``).
5. GitHub Actions runner idle check.
6. Disk space on the workspace drive.
7. Checkout ``geometry`` and ``plan_rules`` hashes.
8. Vendor full-resolution B601-DM link meshes in ``02-design/calcs/.rebot_cache`` (required by near-pair certificate).
9. Generated Isaac USD assets and twin pack freshness.
"""
from __future__ import annotations

import ast
import dataclasses
import hashlib
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..sources import find_repo_root
from ..twin_pack import DEFAULT_PACK_REL, StalePackError, check_pack
from .hashes import current_twin_hashes, lock_sha256
from .runtime import (
    DEFAULT_ISAAC_PY,
    DEFAULT_ORC_PY,
    DEFAULT_WSL_TWIN_PY,
    FORBIDDEN_WSL_SITE,
    github_runner_busy,
    is_windows,
    query_gpu,
    wsl_path,
)

PKG_ROOT = Path(__file__).resolve().parents[2]
SELFCOL_SCRIPT_REL = Path("platform/software/units/orchestrator/02-design/calcs/arm_selfcol_cache.py")
REBOT_CACHE_REL = Path("platform/software/units/orchestrator/02-design/calcs/.rebot_cache")
ARM_USD_REL = Path("platform/software/units/orchestrator/04-build/src/isaac-rl/outputs/usd/arm_b601dm.usd")


@dataclass(frozen=True)
class CheckResult:
    name: str
    status: str  # "pass" | "warn" | "fail" | "skip"
    summary: str
    fix: str = ""
    details: dict[str, Any] = dataclasses.field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


def _vendor_mesh_pins(repo_root: Path) -> dict[str, str]:
    script = repo_root / SELFCOL_SCRIPT_REL
    tree = ast.parse(script.read_text(encoding="utf-8"), filename=str(script))
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name) and tgt.id == "PINS":
                    return dict(ast.literal_eval(node.value))
    return {}


def check_twin_hashes(repo_root: Path) -> CheckResult:
    try:
        h = current_twin_hashes(repo_root)
        return CheckResult(
            name="twin_hashes",
            status="pass",
            summary=f"geometry={h['geometry']} plan_rules={h['plan_rules']}",
            details=h,
        )
    except Exception as exc:  # noqa: BLE001
        return CheckResult("twin_hashes", "fail", f"could not compute twin hashes: {exc}")


def check_lock_hash(pkg_root: Path) -> CheckResult:
    sha = lock_sha256(pkg_root)
    if not sha:
        return CheckResult(
            "lock_hash", "fail", "requirements-lock.txt missing", "Restore isaac-rl/requirements-lock.txt."
        )
    return CheckResult("lock_hash", "pass", f"requirements-lock.txt sha256={sha[:16]}", details={"sha256": sha})


def check_disk_space(repo_root: Path, *, warn_gb: float = 15.0, fail_gb: float = 5.0) -> CheckResult:
    usage = shutil.disk_usage(repo_root)
    free_gb = round(usage.free / (1024**3), 1)
    if free_gb < fail_gb:
        return CheckResult(
            "disk_space",
            "fail",
            f"{free_gb} GB free (< {fail_gb} GB minimum)",
            "Free disk space under .work/ or runner _work before running training or renders.",
            {"free_gb": free_gb},
        )
    if free_gb < warn_gb:
        return CheckResult(
            "disk_space",
            "warn",
            f"{free_gb} GB free (< {warn_gb} GB recommended)",
            "Prune old scratch runs under .work/.",
            {"free_gb": free_gb},
        )
    return CheckResult("disk_space", "pass", f"{free_gb} GB free", details={"free_gb": free_gb})


def check_vendor_meshes(repo_root: Path) -> CheckResult:
    pins = _vendor_mesh_pins(repo_root)
    cache = repo_root / REBOT_CACHE_REL
    missing: list[str] = []
    mismatched: list[str] = []
    for link, want_sha in sorted(pins.items()):
        stl = cache / "Rebot_Arm_description" / "DM" / "meshes" / "collision" / f"{link}.STL"
        if not stl.is_file():
            missing.append(link)
        else:
            got = hashlib.sha256(stl.read_bytes()).hexdigest()
            if got != want_sha:
                mismatched.append(link)
    if missing or mismatched:
        parts = []
        if missing:
            head = ", ".join(missing[:3])
            label = f"missing {len(missing)} ({head}...)" if len(missing) > 3 else f"missing {head}"
            parts.append(label)
        if mismatched:
            parts.append(f"sha mismatch: {', '.join(mismatched)}")
        fix_cmd = (
            r"Run: C:\venvs\mcore-orc\Scripts\python.exe "
            r"platform\software\units\orchestrator\02-design\calcs\arm_selfcol_cache.py --fetch-only"
        )
        return CheckResult(
            "vendor_meshes",
            "fail",
            "; ".join(parts),
            fix_cmd,
            {"missing": missing, "mismatched": mismatched},
        )
    return CheckResult("vendor_meshes", "pass", f"all {len(pins)} pinned B601-DM STL meshes verified")


def check_generated_assets(repo_root: Path) -> CheckResult:
    usd = repo_root / ARM_USD_REL
    pack = repo_root / DEFAULT_PACK_REL
    problems: list[str] = []
    fixes: list[str] = []
    if not usd.is_file():
        problems.append("outputs/usd/arm_b601dm.usd missing")
        fixes.append(r"C:\venvs\mcore-isaac\Scripts\python.exe scripts\export_isaac_usd.py")
    if not pack.is_file():
        problems.append("outputs/twin_pack/twin_pack.npz missing")
        fixes.append("wsl nice -n 10 ~/venvs/mcore-twin/bin/python scripts/export_twin_pack.py")
    else:
        import json

        import numpy as np

        try:
            with np.load(pack, allow_pickle=False) as z:
                meta = json.loads(str(z["pack_meta"]))
            check_pack(meta, repo_root)
        except StalePackError as exc:
            problems.append(str(exc))
            fixes.append("wsl nice -n 10 ~/venvs/mcore-twin/bin/python scripts/export_twin_pack.py")
        except Exception as exc:  # noqa: BLE001
            problems.append(f"could not read twin_pack.npz: {exc}")
            fixes.append("wsl nice -n 10 ~/venvs/mcore-twin/bin/python scripts/export_twin_pack.py")
    if problems:
        return CheckResult("generated_assets", "warn", "; ".join(problems), " ; ".join(fixes))
    return CheckResult("generated_assets", "pass", "Isaac USD assets and twin_pack.npz present and fresh")


def check_preset_venvs(repo_root: Path) -> CheckResult:
    missing: list[str] = []
    versions: dict[str, str] = {}
    for label, path in (("mcore-isaac", DEFAULT_ISAAC_PY), ("mcore-orc", DEFAULT_ORC_PY)):
        if not path.is_file():
            missing.append(f"{label} ({path})")
        else:
            res = subprocess.run([str(path), "--version"], capture_output=True, text=True, check=False)
            versions[label] = res.stdout.strip() or res.stderr.strip()
    wsl_res = subprocess.run(
        ["wsl", "-e", "bash", "-lc", f"{DEFAULT_WSL_TWIN_PY} --version"],
        capture_output=True,
        text=True,
        check=False,
    )
    if wsl_res.returncode != 0:
        missing.append(f"WSL {DEFAULT_WSL_TWIN_PY}")
    else:
        versions["wsl-mcore-twin"] = wsl_res.stdout.strip()
    if missing:
        return CheckResult(
            "preset_venvs",
            "fail",
            "missing: " + ", ".join(missing),
            "Provision RBPC preset venvs per docs/simulation/framework/machine-setup.md "
            "(never pip-install into them automatically).",
            {"versions": versions},
        )
    summary = ", ".join(f"{k}={v}" for k, v in versions.items())
    return CheckResult("preset_venvs", "pass", summary, details={"versions": versions})


def check_gpu() -> CheckResult:
    info = query_gpu()
    if not info.get("ok"):
        return CheckResult(
            "gpu",
            "fail",
            f"GPU query failed: {info.get('error')}",
            "Check NVIDIA driver and CUDA_VISIBLE_DEVICES=0.",
        )
    name = info["name"]
    used = info["memory_used_mib"]
    total = info["memory_total_mib"]
    util = info["utilization_gpu_pct"]
    status = "pass" if "5070 Ti" in name else "warn"
    return CheckResult(
        "gpu",
        status,
        f"{name} (driver {info['driver_version']}, {used}/{total} MiB, util {util}%)",
        "" if status == "pass" else "Expected RTX 5070 Ti on GPU 0; check CUDA_VISIBLE_DEVICES=0.",
        details=info,
    )


def check_wsl_native_twin(repo_root: Path) -> CheckResult:
    root_w = wsl_path(repo_root)
    py_check = (
        "import importlib.util, pathlib; "
        "sp = importlib.util.find_spec('mcore_twin_native'); "
        "assert sp and sp.origin, 'mcore_twin_native not found'; "
        "print('IMPORTED:', pathlib.Path(sp.origin).resolve())"
    )
    cmd = (
        f"unset PYTHONPATH && cd ~ && "
        f"{DEFAULT_WSL_TWIN_PY} {root_w}/tools/rbpc_twin_check.py native && "
        f'{DEFAULT_WSL_TWIN_PY} -c "{py_check}" && '
        f'if [ -d "$HOME/build/p4/site/mcore_twin_native" ]; then echo STALE_SITE_PRESENT; fi'
    )
    res = subprocess.run(["wsl", "-e", "bash", "-lc", cmd], capture_output=True, text=True, check=False)
    out = (res.stdout + "\n" + res.stderr).strip()
    if res.returncode != 0:
        return CheckResult(
            "wsl_native_twin",
            "fail",
            out.splitlines()[-1] if out else f"exit {res.returncode}",
            "Rebuild the native twin in WSL per docs/operations/rbpc-actions-runner.md ('Rebuild the native twin').",
        )
    imported_line = next((ln for ln in out.splitlines() if ln.startswith("IMPORTED:")), "")
    imported_path = imported_line.removeprefix("IMPORTED:").strip()
    if FORBIDDEN_WSL_SITE in imported_path:
        return CheckResult(
            "wsl_native_twin",
            "fail",
            f"imported stale twin from {imported_path}",
            "Unset PYTHONPATH and remove ~/build/p4/site so only ~/venvs/mcore-twin is imported.",
        )
    note = (
        " (note: unused ~/build/p4/site exists on disk; mcore-rl never adds it to PYTHONPATH)"
        if "STALE_SITE_PRESENT" in out
        else ""
    )
    return CheckResult(
        "wsl_native_twin",
        "pass",
        f"stamp verified; imports {imported_path}{note}",
        details={"imported": imported_path, "stale_site_present": "STALE_SITE_PRESENT" in out},
    )


def check_orc_checkout_hygiene(repo_root: Path) -> CheckResult:
    root_w = wsl_path(repo_root)
    failures: list[str] = []
    for label, exe in (("mcore-isaac", DEFAULT_ISAAC_PY), ("mcore-orc", DEFAULT_ORC_PY)):
        if exe.is_file():
            res = subprocess.run(
                [str(exe), str(repo_root / "tools" / "rbpc_twin_check.py"), "orc"],
                cwd=str(Path.home()),
                capture_output=True,
                text=True,
                check=False,
            )
            if res.returncode != 0:
                failures.append(f"{label}: {res.stdout.strip()}")
    wsl_cmd = f"unset PYTHONPATH && cd ~ && {DEFAULT_WSL_TWIN_PY} {root_w}/tools/rbpc_twin_check.py orc"
    wsl_res = subprocess.run(["wsl", "-e", "bash", "-lc", wsl_cmd], capture_output=True, text=True, check=False)
    if wsl_res.returncode != 0:
        failures.append(f"wsl-mcore-twin: {wsl_res.stdout.strip()}")
    if failures:
        return CheckResult(
            "checkout_hygiene",
            "fail",
            "; ".join(failures),
            "Remove non-checkout copies of mcore_orc / mcore_isaac_rl from preset venvs (ask owner first).",
        )
    return CheckResult("checkout_hygiene", "pass", "no stray mcore_orc / mcore_isaac_rl copies outside checkout")


def check_runner_idle() -> CheckResult:
    if github_runner_busy():
        return CheckResult(
            "github_runner",
            "fail",
            "GitHub Actions runner is currently executing a job",
            "Wait for the active Actions job to finish before starting a GPU training or gate run.",
        )
    return CheckResult("github_runner", "pass", "idle (0 active runner jobs)")


def run_doctor(
    *,
    repo_root: Path | None = None,
    pkg_root: Path | None = None,
    cpu_only: bool = False,
) -> list[CheckResult]:
    """Run all ``mcore-rl doctor`` checks and return structured results."""
    root = (repo_root or find_repo_root()).resolve()
    pkg = (pkg_root or PKG_ROOT).resolve()
    results = [
        check_twin_hashes(root),
        check_lock_hash(pkg),
        check_disk_space(root),
        check_vendor_meshes(root),
        check_generated_assets(root),
    ]
    if cpu_only or not is_windows():
        for name in ("preset_venvs", "gpu", "wsl_native_twin", "checkout_hygiene", "github_runner"):
            results.append(CheckResult(name, "skip", "skipped (--cpu-only or non-RBPC host)"))
    else:
        results.extend([
            check_preset_venvs(root),
            check_gpu(),
            check_wsl_native_twin(root),
            check_orc_checkout_hygiene(root),
            check_runner_idle(),
        ])
    return results


def doctor_passed(results: list[CheckResult]) -> bool:
    return all(r.status != "fail" for r in results)


def format_doctor_report(results: list[CheckResult]) -> str:
    lines = ["mcore-rl doctor", "=" * 60]
    for r in results:
        tag = f"[{r.status.upper():4s}]"
        lines.append(f"{tag} {r.name:18s} {r.summary}")
        if r.fix and r.status in ("fail", "warn"):
            lines.append(f"       fix: {r.fix}")
    lines.append("=" * 60)
    ok = doctor_passed(results)
    lines.append("RESULT: PASS" if ok else "RESULT: FAIL")
    return "\n".join(lines)
