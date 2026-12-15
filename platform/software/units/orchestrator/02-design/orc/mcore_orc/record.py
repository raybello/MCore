"""Run record (SYS-019, SW-ORC-R05): SQLite `runs.db` + PNG files under `data/runs/<run_id>/`.

Every run logs the recipe (name, version, SHA-256 of its YAML), every step with its arguments, result, refusals and
twin check, every set-point written, every measurement, every image, every event and alarm, the PackML transitions
and development-mode entries (who, when, duration). The model snapshot after each completed step makes a run
resumable from its last completed step (SW-ORC-R04).
"""
from __future__ import annotations

import json
import sqlite3
import threading
import time
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, recipe TEXT, version TEXT, recipe_sha256 TEXT, mode TEXT,
  operator TEXT, simulated INTEGER, lot_d_mm REAL, slots TEXT, steps_json TEXT, started REAL, ended REAL,
  state TEXT, last_done INTEGER DEFAULT -1, model_json TEXT, wall_started REAL);
CREATE TABLE IF NOT EXISTS steps (run_id TEXT, idx INTEGER, step_id TEXT, action TEXT, args_json TEXT, wafer TEXT,
  started REAL, ended REAL, status TEXT, result_json TEXT, refusals_json TEXT, motion_json TEXT,
  PRIMARY KEY (run_id, idx, started));
CREATE TABLE IF NOT EXISTS setpoints (run_id TEXT, t REAL, path TEXT, value_json TEXT);
CREATE TABLE IF NOT EXISTS measurements (run_id TEXT, t REAL, wafer TEXT, kind TEXT, value_json TEXT);
CREATE TABLE IF NOT EXISTS images (run_id TEXT, t REAL, wafer TEXT, role TEXT, path TEXT);
CREATE TABLE IF NOT EXISTS events (run_id TEXT, t REAL, kind TEXT, data_json TEXT);
CREATE TABLE IF NOT EXISTS devmode (who TEXT, started REAL, ended REAL, note TEXT);
"""


class Recorder:
    def __init__(self, root: Path | str):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        # one connection shared by the engine task and the API's worker threads, serialised by a lock
        self.db = sqlite3.connect(self.root / "runs.db", check_same_thread=False)
        self.lock = threading.RLock()
        with self.lock:
            self.db.executescript(SCHEMA)
            self.db.commit()

    def close(self) -> None:
        self.db.close()

    def _x(self, sql: str, *args) -> None:
        with self.lock:
            self.db.execute(sql, args)
            self.db.commit()

    def _q(self, sql: str, *args) -> tuple[list[str], list[tuple]]:
        with self.lock:
            cur = self.db.execute(sql, args)
            return [c[0] for c in cur.description], cur.fetchall()

    def start_run(self, run_id: str, recipe: str, version: str, sha: str, mode: str, operator: str, simulated: bool,
                  lot_d_mm: float, slots: list[int], steps: list[dict], t: float) -> None:
        self._x("INSERT INTO runs (id, recipe, version, recipe_sha256, mode, operator, simulated, lot_d_mm, slots, "
                "steps_json, started, state, wall_started) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", run_id, recipe, version,
                sha, mode, operator, int(simulated), lot_d_mm, json.dumps(slots), json.dumps(steps), t, "Execute",
                time.time())

    def step(self, run_id: str, idx: int, step: dict, wafer: str | None, t0: float, t1: float, status: str,
             result: dict | None, refusals: list | None = None, motion: dict | None = None) -> None:
        self._x("INSERT INTO steps VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", run_id, idx, step.get("id"), step["action"],
                json.dumps(step.get("args", {})), wafer, t0, t1, status, json.dumps(result, default=str),
                json.dumps(refusals or [], default=str), json.dumps(motion, default=str) if motion else None)

    def done(self, run_id: str, idx: int, model: dict) -> None:
        self._x("UPDATE runs SET last_done=?, model_json=? WHERE id=?", idx, json.dumps(model, default=str), run_id)

    def setpoint(self, run_id: str, t: float, path: str, value) -> None:
        self._x("INSERT INTO setpoints VALUES (?,?,?,?)", run_id, t, path, json.dumps(value))

    def measurement(self, run_id: str, t: float, wafer: str | None, kind: str, value) -> None:
        self._x("INSERT INTO measurements VALUES (?,?,?,?,?)", run_id, t, wafer, kind, json.dumps(value, default=str))

    def image(self, run_id: str, t: float, wafer: str | None, role: str, png: bytes) -> Path:
        d = self.root / "runs" / run_id
        d.mkdir(parents=True, exist_ok=True)
        p = d / f"{int(t * 1000):010d}_{role}_{wafer or 'cell'}.png"
        p.write_bytes(png)
        self._x("INSERT INTO images VALUES (?,?,?,?,?)", run_id, t, wafer, role, str(p.relative_to(self.root)))
        return p

    def event(self, run_id: str, t: float, kind: str, data: dict) -> None:
        self._x("INSERT INTO events VALUES (?,?,?,?)", run_id, t, kind, json.dumps(data, default=str))

    def end_run(self, run_id: str, t: float, state: str) -> None:
        self._x("UPDATE runs SET ended=?, state=? WHERE id=?", t, state, run_id)

    def devmode(self, who: str, started: float, ended: float | None, note: str = "") -> None:
        self._x("INSERT INTO devmode VALUES (?,?,?,?)", who, started, ended, note)

    # ---- reading
    def run(self, run_id: str) -> dict | None:
        cols, rows = self._q("SELECT * FROM runs WHERE id=?", run_id)
        return dict(zip(cols, rows[0])) if rows else None

    def runs(self) -> list[dict]:
        cols, rows = self._q("SELECT id, recipe, version, state, started, ended FROM runs ORDER BY wall_started")
        return [dict(zip(cols, r)) for r in rows]

    def steps(self, run_id: str) -> list[dict]:
        cols, rows = self._q("SELECT * FROM steps WHERE run_id=? ORDER BY started, idx", run_id)
        return [dict(zip(cols, r)) for r in rows]

    def table(self, name: str, run_id: str) -> list[dict]:
        assert name in ("setpoints", "measurements", "images", "events")
        cols, rows = self._q(f"SELECT * FROM {name} WHERE run_id=? ORDER BY t", run_id)
        return [dict(zip(cols, r)) for r in rows]

    def report_html(self, run_id: str) -> str:
        """Per-run report (SW-UI-R02 renders its own; this is the engine's plain HTML export)."""
        r = self.run(run_id) or {}
        rows = "".join(f"<tr><td>{s['idx']}</td><td>{s['action']}</td><td>{s['wafer'] or ''}</td>"
                       f"<td>{s['started']:.1f}</td><td>{s['ended']:.1f}</td><td>{s['status']}</td></tr>"
                       for s in self.steps(run_id))
        meas = "".join(f"<tr><td>{m['t']:.1f}</td><td>{m['wafer'] or ''}</td><td>{m['kind']}</td>"
                       f"<td>{m['value_json'][:120]}</td></tr>" for m in self.table("measurements", run_id))
        return (f"<!doctype html><meta charset=utf-8><title>Run {run_id}</title><h1>Run {run_id}</h1>"
                f"<p>Recipe {r.get('recipe')} v{r.get('version')} (sha256 {r.get('recipe_sha256', '')[:12]}), "
                f"mode {r.get('mode')}, state {r.get('state')}, simulated {bool(r.get('simulated'))}</p>"
                f"<h2>Steps</h2><table><tr><th>#</th><th>action</th><th>wafer</th><th>start s</th><th>end s</th>"
                f"<th>status</th></tr>{rows}</table><h2>Measurements</h2><table>{meas}</table>")
