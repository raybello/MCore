"""RBPC runtime controls: BelowNormal priority, single-twin WSL bridge, GPU lock, runner check, heartbeats.

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC)

Enforces every RBPC workstation rule inside the framework:
* Windows GPU / CPU subprocesses run at ``BELOW_NORMAL_PRIORITY_CLASS`` (``0x00004000``);
  WSL subprocesses run under ``nice -n 10`` with ``MCORE_ORC_TWIN_THREADS=1``.
* **One native twin:** WSL commands NEVER put ``~/build/p4/site`` on ``PYTHONPATH``.
  Every WSL call imports ``mcore_twin_native`` from ``~/venvs/mcore-twin``, verifies the
  ``SOURCE_SHA256`` build stamp of the module actually imported via ``tools/rbpc_twin_check.py``,
  and refuses any mismatch or shadow path.
* **Privacy:** GPU status uses ``nvidia-smi --query-gpu=...`` only (never bare ``nvidia-smi``)
  and never logs desktop programs or process names.
* **TMPDIR:** always routed to ``<worktree>/.work/tmp``.
* **Concurrency:** file lock under ``<worktree>/.work/rbpc_gpu.lock`` + GitHub Actions runner
  idle check before every GPU stage.
"""
from __future__ import annotations

import json
import os
import platform
import shlex
import subprocess
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..sources import find_repo_root

BELOW_NORMAL_PRIORITY_CLASS = 0x00004000

DEFAULT_ISAAC_PY = Path(r"C:\venvs\mcore-isaac\Scripts\python.exe")
DEFAULT_ORC_PY = Path(r"C:\venvs\mcore-orc\Scripts\python.exe")
DEFAULT_WSL_TWIN_PY = "$HOME/venvs/mcore-twin/bin/python"
FORBIDDEN_WSL_SITE = "build/p4/site"

GPU_QUERY_FIELDS = (
    "name",
    "driver_version",
    "memory.total",
    "memory.used",
    "utilization.gpu",
)


def is_windows() -> bool:
    return platform.system() == "Windows"


def work_dir(repo_root: Path | None = None) -> Path:
    root = (repo_root or find_repo_root()).resolve()
    d = root / ".work"
    d.mkdir(parents=True, exist_ok=True)
    return d


def tmp_dir(repo_root: Path | None = None) -> Path:
    d = work_dir(repo_root) / "tmp"
    d.mkdir(parents=True, exist_ok=True)
    return d


def wsl_path(path: Path) -> str:
    """Convert a Windows path (``C:\\foo\\bar``) to WSL ``/mnt/c/foo/bar``; POSIX paths pass through."""
    p = path.resolve()
    raw = str(p)
    if len(raw) >= 2 and raw[1] == ":":
        drive = raw[0].lower()
        rest = raw[2:].replace("\\", "/")
        return f"/mnt/{drive}{rest}"
    return p.as_posix()


def child_env(repo_root: Path | None = None, extra: dict[str, str] | None = None) -> dict[str, str]:
    """Environment for Windows/CPU child processes with TMPDIR in ``.work/tmp`` and GPU 0 pinned."""
    td = str(tmp_dir(repo_root))
    env = dict(os.environ)
    env["CUDA_VISIBLE_DEVICES"] = "0"
    env["OMNI_KIT_ACCEPT_EULA"] = "YES"
    env["TMPDIR"] = td
    env["TEMP"] = td
    env["TMP"] = td
    if extra:
        env.update(extra)
    return env


def creation_flags() -> int:
    return BELOW_NORMAL_PRIORITY_CLASS if is_windows() else 0


def query_gpu() -> dict[str, Any]:
    """Query GPU 0 using ``nvidia-smi --query-gpu`` only (never prints process tables)."""
    fields = ",".join(GPU_QUERY_FIELDS)
    try:
        res = subprocess.run(
            ["nvidia-smi", f"--query-gpu={fields}", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except FileNotFoundError:
        return {"ok": False, "error": "nvidia-smi not found"}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}
    if res.returncode != 0 or not res.stdout.strip():
        return {"ok": False, "error": (res.stderr or res.stdout).strip() or f"exit {res.returncode}"}
    first = res.stdout.strip().splitlines()[0]
    parts = [p.strip() for p in first.split(",")]
    if len(parts) != len(GPU_QUERY_FIELDS):
        return {"ok": False, "error": f"unexpected nvidia-smi output: {first!r}"}
    return {
        "ok": True,
        "name": parts[0],
        "driver_version": parts[1],
        "memory_total_mib": int(float(parts[2])),
        "memory_used_mib": int(float(parts[3])),
        "utilization_gpu_pct": int(float(parts[4])),
    }


def github_runner_busy() -> bool:
    """Return True if a self-hosted GitHub Actions worker job is active on this host (no process names logged)."""
    if not is_windows():
        return False
    res = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-Command",
            "(Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'Runner.Worker.exe' } "
            "| Measure-Object).Count",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    val = res.stdout.strip()
    return val.isdigit() and int(val) > 0


def wait_for_runner_idle(*, poll_s: int = 30, timeout_s: int = 5400, event_log: EventLogger | None = None) -> None:
    """Wait until no GitHub Actions runner job holds the workstation."""
    deadline = time.monotonic() + timeout_s
    warned = False
    while github_runner_busy():
        if time.monotonic() > deadline:
            raise TimeoutError(f"GitHub Actions runner remained busy after {timeout_s} s")
        if not warned and event_log is not None:
            event_log.emit("runtime", "runner_busy_wait", {"poll_s": poll_s})
            warned = True
        time.sleep(poll_s)


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if is_windows():
        res = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                f"if (Get-Process -Id {pid} -ErrorAction SilentlyContinue) {{ '1' }} else {{ '0' }}",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        return res.stdout.strip() == "1"
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


@contextmanager
def gpu_lock(
    run_id: str,
    *,
    repo_root: Path | None = None,
    wait_s: int = 15,
    timeout_s: int = 5400,
    event_log: EventLogger | None = None,
):
    """Acquire an exclusive GPU lock under ``.work/rbpc_gpu.lock`` and verify the CI runner is idle."""
    wait_for_runner_idle(event_log=event_log)
    lock_path = work_dir(repo_root) / "rbpc_gpu.lock"
    deadline = time.monotonic() + timeout_s
    payload = json.dumps({
        "pid": os.getpid(),
        "run_id": run_id,
        "acquired_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })
    while True:
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(payload)
            break
        except FileExistsError:
            try:
                existing = json.loads(lock_path.read_text(encoding="utf-8"))
                holder_pid = int(existing.get("pid", -1))
            except Exception:  # noqa: BLE001
                holder_pid = -1
            if holder_pid > 0 and not _pid_alive(holder_pid):
                lock_path.unlink(missing_ok=True)
                continue
            if time.monotonic() > deadline:
                raise TimeoutError(f"Timed out waiting for GPU lock {lock_path} (held by pid={holder_pid})")
            if event_log is not None:
                event_log.emit("runtime", "gpu_lock_wait", {"holder_pid": holder_pid})
            time.sleep(wait_s)
    try:
        yield lock_path
    finally:
        lock_path.unlink(missing_ok=True)


def build_wsl_command(
    script_and_args: list[str],
    *,
    repo_root: Path,
    wsl_python: str = DEFAULT_WSL_TWIN_PY,
    verify_twin: bool = True,
    extra_env: dict[str, str] | None = None,
) -> str:
    """Build a safe WSL bash command that enforces the single stamped native twin.

    * Explicitly clears ``PYTHONPATH`` so stale paths such as ``~/build/p4/site`` can never shadow
      ``~/venvs/mcore-twin``.
    * Verifies ``tools/rbpc_twin_check.py native`` and checks that the actually imported
      ``mcore_twin_native.__file__`` resolves inside ``~/venvs/mcore-twin`` (never ``build/p4/site``).
    * Sets ``TMPDIR=<worktree>/.work/tmp`` and ``MCORE_ORC_TWIN_THREADS=1`` and runs with ``nice -n 10``.
    """
    root_w = wsl_path(repo_root)
    quoted_args = " ".join(shlex.quote(a) for a in script_and_args)
    env_bits = [
        f"TMPDIR={shlex.quote(root_w + '/.work/tmp')}",
        "MCORE_ORC_TWIN_THREADS=1",
    ]
    for k, v in (extra_env or {}).items():
        if k == "PYTHONPATH":
            raise ValueError("Refused: setting PYTHONPATH on WSL native-twin calls is forbidden (use the venv build).")
        env_bits.append(f"{k}={shlex.quote(v)}")
    env_cmd = "unset PYTHONPATH && export " + " ".join(env_bits)
    parts = [f"mkdir -p {shlex.quote(root_w + '/.work/tmp')}", f"cd {shlex.quote(root_w)}", env_cmd]
    if verify_twin:
        check_py = (
            "import importlib.util, pathlib; "
            'sp = importlib.util.find_spec("mcore_twin_native"); '
            'assert sp and sp.origin, "mcore_twin_native not installed"; '
            "p = str(pathlib.Path(sp.origin).resolve()); "
            f'assert "{FORBIDDEN_WSL_SITE}" not in p, f"Refused stale twin path: {{p}}"'
        )
        parts.append(f"{wsl_python} {shlex.quote(root_w + '/tools/rbpc_twin_check.py')} native")
        parts.append(f"{wsl_python} -c {shlex.quote(check_py)}")
    parts.append(f"nice -n 10 {wsl_python} {quoted_args}")
    return " && ".join(parts)


def run_wsl_python(
    script_and_args: list[str],
    *,
    repo_root: Path | None = None,
    log_path: Path | None = None,
    verify_twin: bool = True,
    extra_env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess:
    """Execute a Python script inside WSL using the single verified ``~/venvs/mcore-twin``."""
    root = (repo_root or find_repo_root()).resolve()
    bash_cmd = build_wsl_command(script_and_args, repo_root=root, verify_twin=verify_twin, extra_env=extra_env)
    cmd = ["wsl", "-e", "bash", "-lc", bash_cmd]
    if log_path is not None:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as f:
            f.write(f"\n$ wsl: {bash_cmd}\n")
            f.flush()
            res = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, text=True, check=False)
    else:
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        detail = f"see {log_path}" if log_path else (res.stderr or res.stdout)[-1000:]
        raise RuntimeError(f"WSL step failed (exit {res.returncode}): {script_and_args[0]} ({detail})")
    return res


def run_win_python(
    python_exe: Path,
    script_and_args: list[str],
    *,
    cwd: Path,
    repo_root: Path | None = None,
    log_path: Path | None = None,
    extra_env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess:
    """Execute a Windows/local Python subprocess at BelowNormal priority with TMPDIR in ``.work/tmp``."""
    env = child_env(repo_root, extra_env)
    cmd = [str(python_exe), *script_and_args]
    if log_path is not None:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as f:
            f.write(f"\n$ {' '.join(cmd)}\n")
            f.flush()
            res = subprocess.run(
                cmd,
                cwd=str(cwd),
                env=env,
                stdout=f,
                stderr=subprocess.STDOUT,
                text=True,
                creationflags=creation_flags(),
                check=False,
            )
    else:
        res = subprocess.run(
            cmd,
            cwd=str(cwd),
            env=env,
            capture_output=True,
            text=True,
            creationflags=creation_flags(),
            check=False,
        )
    if res.returncode != 0:
        detail = f"see {log_path}" if log_path else (res.stderr or res.stdout)[-1000:]
        raise RuntimeError(f"Subprocess failed (exit {res.returncode}): {script_and_args[0]} ({detail})")
    return res


class EventLogger:
    """Append-only structured heartbeat log (``<run>/events.log``)."""

    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def emit(self, stage: str, event: str, detail: dict[str, Any] | None = None) -> dict[str, Any]:
        rec = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "stage": stage,
            "event": event,
            "detail": detail or {},
        }
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
        return rec
