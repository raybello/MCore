"""SW-ORC API: REST + WebSocket for SW-UI (desktop app) and scripts (SW-ORC-R06, R29-R36; ICD-06 §6.7 successor).

Base path /api/v1. Every route except /auth/login and /health needs `Authorization: Bearer <token>`; WebSockets take
`?token=`. Commands (runs, PackML commands, mode, manual actions) also need the control lock. Names follow PackML and
OPC UA (design.md §2): `packml.state`, `packml.mode`, `UnitMode`, `Hold/Unhold/Abort/Clear/Reset/Stop`.
"""
from __future__ import annotations

import asyncio
import collections
import contextlib
import json
import math
import time
from pathlib import Path
from typing import Any

import yaml
from fastapi import Depends, FastAPI, File, Header, HTTPException, Query, UploadFile, WebSocket, WebSocketDisconnect
from fastapi import Path as PathParam
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from pydantic import BaseModel, Field

from . import __version__, paths, planproc
from . import timing as T
from .actions import describe
from .auth import Auth, Session
from .devices.base import DeviceError
from .engine import Engine, SequenceError, dry_run, validate_steps
from .packml import Command, Mode, State, TransitionError
from .performance import run_performance
from .recipes_lib import RECIPES, SCHEMAS, list_recipes, load_recipe, parse_recipe, schedule
from .record import Recorder
from .sequences import check_upload, compile_any
from .trajectory import thin, with_bodies
from .twin import exclusions as twin_exclusions
from .twin import export as twin_export

API = "/api/v1"
STREAM_HZ = (30, 60)

# Recipe name and version as the recipe schema defines them (schemas/recipe.schema.json). Every request that names a
# recipe is checked against them before the name reaches a file path (data_dir/recipes/{name}@{version}.yaml);
# plan-request and run-request publish the same rules (tests/test_recipe_versions.py keeps them in step).
_RECIPE_SCHEMA = json.loads((Path(__file__).resolve().parent / "schemas" / "recipe.schema.json").read_text())
RECIPE_NAME_PATTERN: str = _RECIPE_SCHEMA["properties"]["name"]["pattern"]
RECIPE_VERSION_PATTERN: str = _RECIPE_SCHEMA["properties"]["version"]["pattern"]
RECIPE_NAME_MAX = 60
RECIPE_VERSION_MAX = 20


class LoginBody(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)
    client: str = Field("", max_length=120)


class RunBody(BaseModel):
    recipe: str | None = Field(None, max_length=RECIPE_NAME_MAX, pattern=RECIPE_NAME_PATTERN)
    version: str | None = Field(None, max_length=RECIPE_VERSION_MAX, pattern=RECIPE_VERSION_PATTERN)
    cassette_slots: list[int] = Field(default_factory=list, max_length=5)
    wafer_d_mm: float | None = Field(None, ge=99.5, le=100.5)
    steps: list[dict] | None = None
    timing: str | None = Field(None, max_length=40, description="arm timing (GET /timings); default classic")


class PlanBody(BaseModel):
    steps: list[dict] | None = None
    recipe: str | None = Field(None, max_length=RECIPE_NAME_MAX, pattern=RECIPE_NAME_PATTERN)
    version: str | None = Field(None, max_length=RECIPE_VERSION_MAX, pattern=RECIPE_VERSION_PATTERN, description="recipe version (an upload, POST /recipes, or the "
                                "built-in's own); absent = the built-in recipe, as before MCORE-261")
    cassette_slots: list[int] = Field(default_factory=lambda: [1], max_length=5)
    wafer_d_mm: float = Field(100.0, ge=99.5, le=100.5)
    force_recompute: bool = False
    timing: str | None = Field(None, max_length=40, description="arm timing (GET /timings); default classic")


class CompileBody(BaseModel):
    kind: str = Field(pattern="^(json|script|graph)$")
    source: Any


class CommandBody(BaseModel):
    command: str


class ModeBody(BaseModel):
    mode: str


class ActionBody(BaseModel):
    action: str
    args: dict = Field(default_factory=dict)


class AcquireBody(BaseModel):
    force: bool = False


class RespondBody(BaseModel):
    allow: bool


def timing_error(e: T.TimingError) -> HTTPException:
    """An unknown or unavailable timing: 400 with the valid names; never replaced by classic (MCORE-261)."""
    return HTTPException(400, {"errors": [{"path": "timing", "reason": str(e)}], "valid": e.valid})


def check_timing(name: str | None) -> str:
    try:
        return T.get(name).name
    except T.TimingError as e:
        raise timing_error(e) from e


def sequence_error(e: SequenceError) -> HTTPException:
    return HTTPException(422, {"errors": e.errors})


class LoopHealth:
    """Wall-clock gaps between station polls and between FW-IO pings (MCORE-248): the control loop's deadlines are a
    0.2 s poll and a ping at least every 1.0 s (the IOB drops its outputs after 2.0 s of silence, ICD-06 6.3)."""

    def __init__(self, n: int = 20000):
        self.gaps: dict[str, collections.deque] = {"poll": collections.deque(maxlen=n),
                                                    "ping": collections.deque(maxlen=n)}
        self.last: dict[str, float] = {}

    def mark(self, kind: str) -> None:
        now = time.monotonic()
        if kind in self.last:
            self.gaps[kind].append(now - self.last[kind])
        self.last[kind] = now

    def summary(self) -> dict:
        out = {}
        for kind, g in self.gaps.items():
            s = sorted(g)
            out[kind] = {"n": len(s), "p50_s": round(s[len(s) // 2], 4) if s else None,
                         "p99_s": round(s[min(len(s) - 1, int(0.99 * len(s)))], 4) if s else None,
                         "max_s": round(s[-1], 4) if s else None}
        return out


PING_PERIOD_S = 0.5  # FW-IO watchdog: a request at least every 1.0 s (ICD-06 6.3); the poll also counts


class Hub:
    """Fan-out of events to WebSocket clients; a slow client drops messages, never blocks the engine."""

    def __init__(self):
        self.queues: set[asyncio.Queue] = set()

    def publish(self, msg: dict) -> None:
        for q in list(self.queues):
            if q.full():
                with contextlib.suppress(asyncio.QueueEmpty):
                    q.get_nowait()
            q.put_nowait(msg)


def create_app(cell_factory, data_dir: Path, users_file: Path | None = None, auth: Auth | None = None,
               ui_dir: Path | None = None, plan_process: bool | None = None, camera_hub=None) -> FastAPI:
    """`ui_dir`: the SW-UI web build to serve at `/` (SW-UI-R03: the same app served as a web app from the cell PC).
    `plan_process`: dry runs and step planning in a separate process (MCORE-248); None = `planproc.enabled()`.
    `camera_hub`: the Isaac Sim frame hub (`devices.isaac_camera.FrameHub`) when live RTX frames are bridged
    (MCORE-270); `GET /cameras/stats` reports it."""
    state: dict = {}
    hub = Hub()
    loop_health = LoopHealth()

    @contextlib.asynccontextmanager
    async def lifespan(app: FastAPI):
        cell = await cell_factory()
        from .plan_cache import PlanCache
        plan_cache_dir = data_dir / "plan_cache"
        cell.plan_cache = PlanCache(plan_cache_dir)
        rec = Recorder(data_dir)
        eng = Engine(cell, rec)
        state.update(cell=cell, rec=rec, eng=eng, auth=auth or Auth.from_file(users_file or data_dir / "users.yaml"),
                     health=loop_health)
        n_events = [len(cell.events)]
        if plan_process if plan_process is not None else planproc.enabled():
            pol_opt = None
            if T.POLICY_SLOT in T.available_names():
                m_pol = T.get(T.POLICY_SLOT)
                prov = getattr(m_pol, "provenance", None)
                pol_opt = {
                    "enable": True,
                    "model_id": prov.model_id if prov is not None else None,
                    "allow_candidate": prov is not None and prov.stage == "candidate",
                    "simulated": bool(getattr(cell.clock, "simulated", False)),
                }
            cell.planner = planproc.PlanProcess(tuple(cell.twin.exclusions) + tuple(cell.twin.self_exclusions),
                                                cache_dir=plan_cache_dir, policy_opt_in=pol_opt)
            state["planner_start"] = asyncio.get_running_loop().create_task(cell.planner.start())

        async def pump():  # cell events -> WS clients; station state poll for the live stream (observer, wall clock)
            while True:
                loop_health.mark("poll")
                ev = cell.events[n_events[0]:] if len(cell.events) >= n_events[0] else cell.events[-50:]
                n_events[0] = len(cell.events)
                for t, kind, data in ev:
                    hub.publish({"type": kind, "t": t, "data": data})
                await cell.refresh_station_state()
                await asyncio.sleep(0.2)

        async def heartbeat():  # FW-IO host watchdog (ICD-06 6.3), independent of the poll
            while True:
                try:
                    await cell.iob.ping()
                    loop_health.mark("ping")
                except DeviceError as e:
                    cell.alarm("ORC_TIMEOUT", str(e), "iob ping")
                await asyncio.sleep(PING_PERIOD_S)
        tasks = [asyncio.get_running_loop().create_task(f()) for f in (pump, heartbeat)]
        try:
            yield
        finally:
            for t in tasks:
                t.cancel()
            if cell.planner is not None:
                cell.planner.close()
            await cell.close()
            rec.close()

    app = FastAPI(title="MCore SW-ORC", version=__version__, lifespan=lifespan, openapi_url=f"{API}/openapi.json",
                  docs_url=f"{API}/docs", redoc_url=None)

    # ------------------------------------------------------------------ dependencies
    def session(authorization: str | None = Header(None)) -> Session:
        tok = (authorization or "").removeprefix("Bearer ").strip()
        s = state["auth"].session(tok)
        if s is None:
            raise HTTPException(401, "login required")
        return s

    def operator(s: Session = Depends(session)) -> Session:
        if not state["auth"].has_role(s, "operator"):
            raise HTTPException(403, "operator role required")
        return s

    def controller(s: Session = Depends(operator)) -> Session:
        if state["auth"].lock_holder != s.token:
            raise HTTPException(403, "this session does not hold the control lock")
        return s

    # ------------------------------------------------------------------ auth and control
    @app.get(f"{API}/health")
    def health():
        return {"ok": True, "version": __version__}

    @app.post(f"{API}/auth/login")
    def login(b: LoginBody):
        s = state["auth"].login(b.username, b.password, b.client)
        if s is None:
            raise HTTPException(401, "bad username or password")
        return {"token": s.token, "role": s.role, "expires": s.expires}

    @app.post(f"{API}/auth/logout")
    def logout(s: Session = Depends(session)):
        state["auth"].logout(s.token)
        return {"ok": True}

    @app.get(f"{API}/control")
    async def control(s: Session = Depends(session)):
        a = state["auth"]
        h = a.holder()
        pend = a.sessions.get(a.pending.by).user if a.pending and a.pending.by in a.sessions else None
        return {"holder": h.user if h else None, "you": a.lock_holder == s.token, "pending_request_by": pend}

    @app.post(f"{API}/control/acquire")
    async def acquire(b: AcquireBody, s: Session = Depends(operator)):
        r = state["auth"].acquire(s, b.force)
        hub.publish({"type": "control", "data": r})
        return r

    @app.post(f"{API}/control/respond")
    async def respond(b: RespondBody, s: Session = Depends(operator)):
        return state["auth"].respond(s, b.allow)

    @app.post(f"{API}/control/release")
    async def release(s: Session = Depends(operator)):
        state["auth"].release(s)
        return {"ok": True}

    # ------------------------------------------------------------------ status
    @app.get(f"{API}/status")
    async def status(s: Session = Depends(session)):
        c, eng = state["cell"], state["eng"]
        try:
            safety = await c.iob.safety()
        except Exception as e:  # noqa: BLE001 - read-back unavailable is reported, not hidden (SW-ORC-R26)
            safety = {"state": "unavailable", "error": str(e)}
        cur = eng.current
        return {"packml": {"state": c.packml.state.value, "mode": c.packml.mode.value,
                           "allowed_commands": c.packml.allowed()},
                "safety": safety, "simulated": c.clock.simulated, "t": c.clock.now(),
                "run": None if cur is None else {"id": cur.run_id, "index": cur.index, "steps": len(cur.steps),
                                                 "state": cur.state, "error": cur.error},
                "alarms": [a.code for a in c.alarms if a.active], "twin_warnings": c.twin.geo.warnings,
                "twin_exclusions": twin_exclusions.describe(c.twin), "loop": state["health"].summary(),
                "planner": "process" if c.planner is not None else "thread",
                "twin_checker": getattr(c.twin, "checker", "python"),
                "shield": c.get_shield().telemetry(active_timing=c.arm.timing)}

    @app.get(f"{API}/shield")
    def shield_status(s: Session = Depends(session)):
        """Live runtime safety shield telemetry and recent decision log (MCORE-269)."""
        c = state["cell"]
        sh = c.get_shield()
        return {"current": sh.telemetry(active_timing=c.arm.timing),
                "history": [d.as_dict() for d in list(sh.history)[-50:]]}

    @app.get(f"{API}/stations")
    async def stations(s: Session = Depends(session)):
        c = state["cell"]
        return {"stations": c.station_state, "wafers": {w.id: w.location for w in c.model.wafers.values()},
                "tools": {n: t.location for n, t in c.model.tools.items()}}

    @app.get(f"{API}/stations/{{sid}}")
    async def station(sid: str, s: Session = Depends(session)):
        c = state["cell"]
        keys = {k: v for k, v in c.station_state.items() if k.startswith(sid)}
        if not keys and sid not in ("WIO-CAS", "WIO-PAL", "PRS-CHK"):
            raise HTTPException(404, f"unknown station {sid}")
        w = c.model.wafer_at(sid)
        return {"id": sid, "state": keys, "wafer": w.id if w else None,
                "process_running": sid in c.station_tasks}

    # ------------------------------------------------------------------ schemas, actions, recipes, sequences
    @app.get(f"{API}/schemas")
    def schemas(s: Session = Depends(session)):
        return {"schemas": sorted(p.name.removesuffix(".schema.json") for p in SCHEMAS.glob("*.schema.json"))}

    @app.get(f"{API}/schemas/{{name}}")
    def get_schema(name: str, s: Session = Depends(session)):
        p = SCHEMAS / f"{name}.schema.json"
        if not p.exists() or "/" in name:
            raise HTTPException(404, "unknown schema")
        return JSONResponse(json.loads(p.read_text()))

    @app.get(f"{API}/actions")
    def actions(s: Session = Depends(session)):
        return {"actions": describe()}

    @app.get(f"{API}/recipes")
    def recipes(s: Session = Depends(session)):
        return {"recipes": list_recipes() + _user_recipes()}

    def _user_recipes():
        d = data_dir / "recipes"
        return [{"name": p.stem.split("@")[0], "version": p.stem.split("@")[1], "user": True}
                for p in sorted(d.glob("*@*.yaml"))] if d.exists() else []

    def _versions(name: str) -> list[str]:
        out = [r["version"] for r in _user_recipes() if r["name"] == name]
        if (RECIPES / f"{name}.yaml").exists():
            out.append(load_recipe(name).version)
        return sorted(set(out))

    def _load(name: str, version: str | None):
        """The recipe a plan or run uses: `version` absent = the built-in (as before MCORE-261); given = the upload
        of that version, else the built-in if it has that version, else 404 naming the versions the cell has."""
        p = data_dir / "recipes" / f"{name}@{version}.yaml"
        if version and p.exists():
            return parse_recipe(p.read_text())
        if not (RECIPES / f"{name}.yaml").exists():
            have = _versions(name)
            raise HTTPException(404, f"unknown recipe {name}" + (f" (versions on this cell: {', '.join(have)}; "
                                                                 "give one as version)" if have else ""))
        r = load_recipe(name)
        if version and r.version != version:
            raise HTTPException(404, f"recipe {name} has no version {version} (versions on this cell: "
                                     f"{', '.join(_versions(name))})")
        return r

    def _source(r) -> dict:
        """Which recipe was resolved, stated on every plan and run answer (nothing planned silently, MCORE-261)."""
        up = data_dir / "recipes" / f"{r.name}@{r.version}.yaml"
        return {"name": r.name, "version": r.version, "sha256": r.sha256,
                "source": "upload" if up.exists() and up.read_text() == r.text else "built-in"}

    @app.get(f"{API}/recipes/{{name}}")
    def recipe(name: str = PathParam(..., max_length=RECIPE_NAME_MAX, pattern=RECIPE_NAME_PATTERN),
               version: str | None = Query(None, max_length=RECIPE_VERSION_MAX, pattern=RECIPE_VERSION_PATTERN),
               s: Session = Depends(session)):
        r = _load(name, version)
        return {"name": r.name, "version": r.version, "sha256": r.sha256, "recipe": r.data}

    @app.post(f"{API}/recipes")
    async def upload_recipe(file: UploadFile = File(...), s: Session = Depends(operator)):
        try:
            text = check_upload(file.filename or "", await file.read(1 << 20 + 1))
            if not (file.filename or "").endswith((".yaml", ".yml")):
                raise SequenceError([{"path": "file", "reason": "a recipe is a .yaml file"}])
            r = parse_recipe(text)
        except SequenceError as e:
            raise sequence_error(e) from e
        if (RECIPES / f"{r.name}.yaml").exists():
            b = load_recipe(r.name)
            if b.version == r.version and b.text != text:   # would shadow the built-in's content under its version
                raise HTTPException(409, f"recipe {r.name} {r.version} is built in with other content; upload it "
                                         "under a new version")
        d = data_dir / "recipes"
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{r.name}@{r.version}.yaml").write_text(text)
        return {"name": r.name, "version": r.version, "sha256": r.sha256}

    @app.post(f"{API}/sequences/compile")
    def compile_seq(b: CompileBody, s: Session = Depends(session)):
        try:
            return {"steps": compile_any(b.kind, b.source)}
        except SequenceError as e:
            raise sequence_error(e) from e
        except (ValueError, TypeError) as e:
            raise HTTPException(422, {"errors": [{"path": "source", "reason": str(e)}]}) from e

    @app.post(f"{API}/sequences/upload")
    async def upload_seq(file: UploadFile = File(...), s: Session = Depends(session)):
        try:
            text = check_upload(file.filename or "", await file.read(1 << 20 + 1))
            fn = (file.filename or "").lower()
            kind = "script" if fn.endswith(".msl") else "json"
            if fn.endswith((".yaml", ".yml")):     # a sequence or graph in YAML (MCORE-261; was parsed as JSON)
                try:
                    data = yaml.safe_load(text)
                except yaml.YAMLError as e:
                    mark = getattr(e, "problem_mark", None)
                    raise HTTPException(422, {"errors": [{"path": f"line {mark.line + 1}" if mark else "file",
                                                          "reason": f"YAML: {getattr(e, 'problem', None) or e}"}]}) from e
                if isinstance(data, dict) and "flow" in data:
                    raise HTTPException(422, {"errors": [{"path": "$.flow", "reason": "this is a recipe, not a "
                                                          "sequence: upload it with POST /recipes"}]})
            else:
                data = text if kind == "script" else json.loads(text)
            if kind == "json" and isinstance(data, dict) and "nodes" in data:
                kind = "graph"
            return {"kind": kind, "steps": compile_any(kind, data)}
        except SequenceError as e:
            raise sequence_error(e) from e
        except json.JSONDecodeError as e:
            raise HTTPException(422, {"errors": [{"path": f"line {e.lineno}", "reason": e.msg}]}) from e

    # ------------------------------------------------------------------ plan / dry run (SW-ORC-R29)
    twin_busy = asyncio.Lock()   # one twin user at a time (dry run in a thread vs runs / manual actions)

    @app.post(f"{API}/plan")
    async def plan(b: PlanBody, s: Session = Depends(session)):
        """The dry run runs in a worker thread so status, the stream and the other clients stay served while it
        checks every hand-off and transit (minutes for a full recipe). The twin has one user at a time: no dry run
        while a run executes, and no run or manual action while a dry run is in progress (409)."""
        c, eng = state["cell"], state["eng"]
        timing = check_timing(b.timing)
        if timing != T.DEFAULT and not bool(getattr(c.clock, "simulated", False)):
            tm = T.get(timing)
            prov = getattr(tm, "provenance", None)
            if prov is None or prov.stage != "production":
                raise HTTPException(
                    403,
                    "commanding real hardware with a policy timing requires stage 'production' "
                    "(candidate models are permitted in simulation and dry-run only)",
                )
        if eng.task is not None and not eng.task.done():
            raise HTTPException(409, "a run is executing; dry run after it ends")
        if twin_busy.locked():
            raise HTTPException(409, "a dry run is already in progress")
        r = _load(b.recipe, b.version) if b.recipe else None
        # the plan a run may reuse is keyed by the resolved recipe content, not the name alone (MCORE-261)
        pkey = (r.name, r.version, r.sha256, tuple(b.cassette_slots), b.wafer_d_mm) if r else None

        if c.planner is not None:  # its own process: the control loop never waits for it (MCORE-248)
            async with twin_busy:
                try:
                    out = await c.planner.plan(c, recipe=r, slots=b.cassette_slots, steps=b.steps,
                                               d_mm=b.wafer_d_mm, force_recompute=b.force_recompute, timing=timing)
                except SequenceError as e:
                    raise sequence_error(e) from e
            out["timing"] = timing
            if r:
                out["recipe"] = _source(r)
            state["last_plan"] = (pkey, out)
            return out

        def work():
            try:
                if r:
                    m = _shadow_with(c, b.cassette_slots)
                    steps = schedule(r, b.cassette_slots, c, b.wafer_d_mm)
                    rmeta = {"name": r.name, "version": r.version, "sha256": r.sha256,
                             "slots": list(b.cassette_slots)}
                    return dry_run(c, steps, lot_d_mm=b.wafer_d_mm, model=m,
                                   force_recompute=b.force_recompute, recipe_meta=rmeta, timing=timing)
                return dry_run(c, b.steps or [], lot_d_mm=b.wafer_d_mm, force_recompute=b.force_recompute,
                               timing=timing)
            except SequenceError as e:
                raise sequence_error(e) from e

        async with twin_busy:
            out = await asyncio.to_thread(work)
        if r:
            out = dict(out, recipe=_source(r))
        state["last_plan"] = (pkey, out)
        return out

    def _shadow_with(c, slots):
        from .actions import shadow
        m = shadow(c.model)
        if not m.wafers:
            m.load_cassette(slots)
        return m

    # ------------------------------------------------------------------ runs
    @app.post(f"{API}/runs")
    async def start_run(b: RunBody, s: Session = Depends(controller)):
        c, eng = state["cell"], state["eng"]
        timing = check_timing(b.timing)
        if timing != T.DEFAULT and not bool(getattr(c.clock, "simulated", False)):
            tm = T.get(timing)
            prov = getattr(tm, "provenance", None)
            if prov is None or prov.stage != "production":
                raise HTTPException(
                    403,
                    "commanding real hardware with a policy timing requires stage 'production' "
                    "(candidate models are permitted in simulation and dry-run only)",
                )
        if twin_busy.locked():
            raise HTTPException(409, "a dry run is in progress")
        try:
            if b.recipe:
                if c.packml.mode is not Mode.PRODUCTION:
                    raise HTTPException(409, "recipes run in Production mode (guided)")
                if b.wafer_d_mm is None:
                    raise HTTPException(422, {"errors": [{"path": "wafer_d_mm", "reason": "required (99.5-100.5 mm, "
                                                          "SW-ORC-R15)"}]})
                if not b.cassette_slots:
                    raise HTTPException(422, {"errors": [{"path": "cassette_slots", "reason": "at least one slot"}]})
                r = _load(b.recipe, b.version)
                if not c.model.wafers:
                    c.model.load_cassette(b.cassette_slots)
                steps = schedule(r, b.cassette_slots, c, b.wafer_d_mm)
                lp = state.get("last_plan")
                pkey = (r.name, r.version, r.sha256, tuple(b.cassette_slots), b.wafer_d_mm)
                plan = lp[1] if lp and lp[0] == pkey else None
                rs = eng.start(steps, r.name, r.version, r.text, s.user, b.wafer_d_mm, b.cassette_slots,
                               timing=timing, plan=plan)
                resolved = _source(r)
            else:
                resolved = None
                if c.packml.mode is Mode.PRODUCTION:
                    raise HTTPException(409, "free sequences run in Manual or Maintenance mode (advanced)")
                steps = validate_steps(b.steps or [])
                d = dry_run(c, steps)
                if not d["ok"]:
                    raise HTTPException(409, {"reason": "dry run failed", "plan": d})
                rs = eng.start(steps, "sequence", "0", json.dumps(steps), s.user, b.wafer_d_mm or 100.0,
                               timing=timing, plan=d)
        except SequenceError as e:
            raise sequence_error(e) from e
        except TransitionError as e:
            raise HTTPException(409, str(e)) from e
        return {"run_id": rs.run_id, "steps": len(rs.steps), "recipe": resolved}

    @app.get(f"{API}/runs")
    def runs(s: Session = Depends(session)):
        return {"runs": state["rec"].runs()}

    @app.get(f"{API}/runs/{{rid}}")
    def run(rid: str, s: Session = Depends(session)):
        r = state["rec"].run(rid)
        if r is None:
            raise HTTPException(404, "unknown run")
        r.pop("steps_json", None)
        r.pop("model_json", None)
        return {"run": r, "steps": state["rec"].steps(rid)}

    @app.get(f"{API}/runs/{{rid}}/performance")
    def performance(rid: str, s: Session = Depends(session)):
        """The run's performance read-out (MCORE-261; schema `performance`): virtual cycle time, per step the
        tightest clearance (least slack to its rule), tilt, slip (null: not modelled) and amber / red."""
        out = run_performance(state["rec"], rid)
        if out is None:
            raise HTTPException(404, "unknown run")
        return out

    @app.get(f"{API}/runs/{{rid}}/trajectory")
    def trajectory(rid: str, max_frames: int = Query(20000, ge=2, le=100000), s: Session = Depends(session)):
        """The simulated run on the virtual clock as /ws/state frames with `arm.bodies` (MCORE-261; schema
        `trajectory`), for playback in the 3D view. Thinned to `max_frames` (`trajectory.thin`: every frame where a
        tool, wafer, lid or state changes is kept). A run without frames (a real run, or one recorded before
        MCORE-261) returns an empty list."""
        rec = state["rec"]
        r = rec.run(rid)
        if r is None:
            raise HTTPException(404, "unknown run")
        frames = rec.frames(rid)
        n = len(frames)
        frames = thin(frames, max_frames)
        meta = rec.meta(rid).get("trajectory") or {}
        return {"run_id": rid, "fps": meta.get("fps"), "frames_total": n, "t0": r.get("started"),
                "t1": r.get("ended"), "frames": with_bodies(state["cell"].twin, frames)}

    @app.get(f"{API}/timings")
    def timings(s: Session = Depends(session)):
        """The arm timings (MCORE-261; schema `timings`): classic is the default and the only working option until
        the trained speed controller registers (timing.POLICY_SLOT)."""
        return {"default": T.DEFAULT, "timings": T.catalogue()}

    @app.get(f"{API}/runs/{{rid}}/report", response_class=HTMLResponse)
    def report(rid: str, s: Session = Depends(session)):
        if state["rec"].run(rid) is None:
            raise HTTPException(404, "unknown run")
        return state["rec"].report_html(rid)

    def _cmd(fn):
        try:
            fn()
        except TransitionError as e:
            raise HTTPException(409, str(e)) from e
        return {"packml": state["cell"].packml.state.value}

    @app.post(f"{API}/runs/{{rid}}/pause")
    async def pause(rid: str, s: Session = Depends(controller)):
        return _cmd(state["eng"].hold)

    @app.post(f"{API}/runs/{{rid}}/resume")
    async def resume(rid: str, s: Session = Depends(controller)):
        eng = state["eng"]
        if state["cell"].packml.state in (State.HELD, State.HOLDING):
            return _cmd(eng.unhold)
        try:
            rs = eng.resume_from_record(rid)
        except (KeyError, TransitionError) as e:
            raise HTTPException(409, str(e)) from e
        return {"run_id": rs.run_id, "from_index": rs.index}

    @app.post(f"{API}/runs/{{rid}}/abort")
    async def abort(rid: str, s: Session = Depends(controller)):
        return _cmd(state["eng"].abort)

    @app.post(f"{API}/command")
    async def command(b: CommandBody, s: Session = Depends(controller)):
        eng = state["eng"]
        fn = {"Hold": eng.hold, "Unhold": eng.unhold, "Abort": eng.abort, "Clear": eng.clear, "Reset": eng.reset,
              "Stop": lambda: state["cell"].packml.command(Command.STOP)}.get(b.command)
        if fn is None:
            raise HTTPException(422, {"errors": [{"path": "command", "reason": f"unknown command {b.command}"}]})
        return _cmd(fn)

    @app.post(f"{API}/mode")
    async def mode(b: ModeBody, s: Session = Depends(controller)):
        c = state["cell"]
        try:
            m = Mode(b.mode)
        except ValueError as e:
            raise HTTPException(422, {"errors": [{"path": "mode", "reason": "Production | Manual | Maintenance"}]}) from e
        if m is Mode.MAINTENANCE:  # development mode needs the hardware key switch (SYS-016, ADR-0019)
            inp = (await c.iob.safety())["inputs"]
            if inp.get("key_dev_mode") is not True:
                raise HTTPException(409, "development (Maintenance) mode needs the key switch in MAINT")
            state["rec"].devmode(s.user, c.clock.now(), None, "entered")
        try:
            c.packml.set_mode(m)
            c.arm.set_mode("maintenance" if m is Mode.MAINTENANCE else "auto", m is Mode.MAINTENANCE)
        except TransitionError as e:
            raise HTTPException(409, str(e)) from e
        return {"mode": c.packml.mode.value}

    @app.post(f"{API}/manual/action")
    async def manual_action(b: ActionBody, s: Session = Depends(controller)):
        c, eng = state["cell"], state["eng"]
        if twin_busy.locked():
            raise HTTPException(409, "a dry run is in progress")
        if c.packml.mode is Mode.PRODUCTION:
            raise HTTPException(409, "manual actions need Manual or Maintenance mode")
        try:
            steps = validate_steps([{"action": b.action, "args": b.args}])
            d = dry_run(c, steps)
            if not d["ok"]:
                raise HTTPException(409, {"reason": "dry run failed", "plan": d})
            rs = eng.start(steps, "manual", "0", json.dumps(steps), s.user)
        except SequenceError as e:
            raise sequence_error(e) from e
        except TransitionError as e:
            raise HTTPException(409, str(e)) from e
        return {"run_id": rs.run_id, "plan": d}

    @app.post(f"{API}/manual/jog")
    async def jog(b: ActionBody, s: Session = Depends(controller)):
        return await manual_action(ActionBody(action="move_joints", args=b.args), s)

    @app.get(f"{API}/alarms")
    def alarms(s: Session = Depends(session)):
        return {"alarms": [a.__dict__ for a in state["cell"].alarms[-500:]]}

    @app.post(f"{API}/alarms/ack")
    def ack(s: Session = Depends(operator)):
        for a in state["cell"].alarms:
            a.active = False
        return {"ok": True}

    @app.get(f"{API}/cameras/{{role}}/frame")
    def frame(role: str, s: Session = Depends(session)):
        cam = state["cell"].cameras.get(role)
        if cam is None:
            raise HTTPException(404, "unknown camera role")
        return Response(cam.png(), media_type="image/png")

    @app.get(f"{API}/cameras/stats")
    def camera_stats(s: Session = Depends(session)):
        """Frames, rate and bridge-to-SW-ORC latency per role while the Isaac Sim bridge runs (MCORE-270)."""
        return {"source": "isaac" if camera_hub is not None else "synthetic",
                "roles": camera_hub.summary() if camera_hub is not None else {}}

    # ------------------------------------------------------------------ twin scene for the 3D app (SW-ORC-R27, R30)
    @app.get(f"{API}/twin/scene")
    def scene(s: Session = Depends(session)):
        c = state["cell"]
        reg = yaml.safe_load(paths.units_registry().read_text())
        upath = {u["id"]: u["path"] for u in reg["units"]}
        from .twin.geometry import frame_matrix, transform
        layout = yaml.safe_load(paths.placements().read_text())
        frames = layout.get("frames") or {}
        units = []
        for uid, e in (layout.get("units") or {}).items():
            m = frame_matrix(e.get("frame"), frames) @ transform(e.get("position", [0, 0, 0]),
                                                                 e.get("rotation", [0, 0, 0]))
            glb = paths.repo_root() / upath.get(uid, "?") / "02-design/cad/export" / f"{uid}.glb"
            units.append({"id": uid, "matrix": m.round(6).tolist(), "source": c.twin.geo.sources.get(uid),
                          "glb": f"{API}/twin/assets/{uid}.glb" if glb.exists() else None,
                          "mesh": f"{API}/twin/mesh/{uid}.glb" if uid in twin_export.display_geometry().sources else None,
                          "envelope": e.get("envelope")})
        return {"frame": "bench, mm, Z up", "units": units, "articulations": c.twin.cfg["articulations"],
                "tool_units": c.twin.cfg["tool_units"], "rules": c.twin.rules,
                "arm": {"model": "reBot B601-DM (ARM-INT URDF)", "park_deg": list(c.arm.state().q_deg)},
                "warnings": c.twin.geo.warnings, "seats": twin_export.seats(),
                "articulations_resolved": twin_export.articulations(c.twin),
                "tool_mounts": _tool_mounts(), "rigid_followers": _followers()}

    def _followers() -> dict:
        if "followers" not in state:
            state["followers"] = twin_export.rigid_followers(state["cell"].twin)
        return state["followers"]

    def _tool_mounts() -> dict:
        if "tool_mounts" not in state:
            state["tool_mounts"] = twin_export.tool_mounts(state["cell"].twin)
        return state["tool_mounts"]

    @app.get(f"{API}/twin/arm")
    def twin_arm(s: Session = Depends(session)):
        if "arm_model" not in state:
            state["arm_model"] = twin_export.arm_model(state["cell"].twin)
        return state["arm_model"]

    @app.get(f"{API}/twin/mesh/{{name}}")
    def twin_mesh(name: str, s: Session = Depends(session)):
        uid = name.removesuffix(".glb")
        cache = state.setdefault("unit_glb", {})
        if uid not in cache:
            cache[uid] = twin_export.unit_glb(twin_export.display_geometry(), uid)
        if cache[uid] is None:
            raise HTTPException(404, "the twin has no geometry for this unit")
        return Response(cache[uid], media_type="model/gltf-binary")

    @app.get(f"{API}/twin/assets/{{name}}")
    def asset(name: str, s: Session = Depends(session)):
        reg = yaml.safe_load(paths.units_registry().read_text())
        uid = name.removesuffix(".glb")
        u = next((u for u in reg["units"] if u["id"] == uid), None)
        p = paths.repo_root() / u["path"] / "02-design/cad/export" / f"{uid}.glb" if u else None
        if p is None or not p.exists():
            raise HTTPException(404, "no GLB for this unit")
        return FileResponse(p, media_type="model/gltf-binary")

    # ------------------------------------------------------------------ simulation controls (simulated cells only)
    @app.post(f"{API}/sim/speed")
    async def sim_speed(speed: float = Query(..., gt=0), s: Session = Depends(controller)):
        c = state["cell"]
        if not c.clock.simulated:
            raise HTTPException(409, "not a simulated cell")
        c.clock.speed = speed if speed < 1e6 else math.inf
        return {"speed": speed}

    # ------------------------------------------------------------------ WebSockets
    def _ws_session(token: str | None) -> Session | None:
        return state["auth"].session(token)

    @app.websocket(f"{API}/ws/state")
    async def ws_state(ws: WebSocket, token: str | None = None, hz: int = 30):
        if _ws_session(token) is None:
            await ws.close(code=4401)
            return
        hz = min(max(hz, STREAM_HZ[0]), STREAM_HZ[1])
        await ws.accept()
        c = state["cell"]
        poses: dict = {}
        try:
            seq = 0
            while True:
                t0 = time.monotonic()
                snap = c.snapshot()
                arm = snap["arm"]
                q = tuple(round(float(x), 3) for x in arm["joints_deg"])
                key = (q, arm["tool"], "PADDLE" in snap["wafers"].values())
                if key not in poses:  # bench-frame pose of every twin body, for the app's 3D view (SW-UI-R05)
                    if len(poses) > 256:
                        poses.clear()
                    poses[key] = twin_export.body_poses(c.twin, list(key[0]), key[1], key[2])
                arm["bodies"] = poses[key]
                snap["seq"] = seq
                seq += 1
                await ws.send_json({"type": "state", "hz": hz, "data": snap})
                await asyncio.sleep(max(0.0, 1.0 / hz - (time.monotonic() - t0)))
        except (WebSocketDisconnect, RuntimeError):
            return

    @app.websocket(f"{API}/ws")
    async def ws_events(ws: WebSocket, token: str | None = None):
        if _ws_session(token) is None:
            await ws.close(code=4401)
            return
        await ws.accept()
        q: asyncio.Queue = asyncio.Queue(maxsize=500)
        hub.queues.add(q)
        try:
            while True:
                await ws.send_json(await q.get())
        except (WebSocketDisconnect, RuntimeError):
            return
        finally:
            hub.queues.discard(q)

    @app.websocket(f"{API}/ws/camera/{{role}}")
    async def ws_camera(ws: WebSocket, role: str, token: str | None = None):
        """Every new frame of one camera as a binary message: uint32 BE header length | JSON header | pixels, gray8
        or rgb8 per the header `encoding` (devices.isaac_camera wire format, header carries t_glass_ns and t_orc_ns). Without the Isaac Sim bridge
        the synthetic CameraSim frame is sent at 2 Hz in the same format."""
        if _ws_session(token) is None:
            await ws.close(code=4401)
            return
        cam = state["cell"].cameras.get(role) if "cell" in state else None
        if cam is None:
            await ws.close(code=4404)
            return
        await ws.accept()
        from .devices.isaac_camera import encode_frame
        last = -1
        seq = 0
        try:
            while True:
                hub_ = getattr(cam, "hub", None)
                if hub_ is not None:
                    cur = await asyncio.to_thread(hub_.wait_new, role, last, 1.0)
                    if cur is None:
                        continue
                    last = int(cur.header["frame_id"])
                    hdr = dict(cur.header, t_send_ns=time.time_ns())
                    await ws.send_bytes(encode_frame(hdr, cur.pixels.tobytes()))
                else:
                    img = cam.frame()
                    seq += 1
                    hdr = {"role": role, "frame_id": seq, "t_glass_ns": time.time_ns(), "w": int(img.shape[1]),
                           "h": int(img.shape[0]), "encoding": "gray8", "synthetic": True}
                    await ws.send_bytes(encode_frame(hdr, img.astype("uint8").tobytes()))
                    await asyncio.sleep(0.5)
        except (WebSocketDisconnect, RuntimeError):
            return

    if ui_dir is not None and Path(ui_dir).is_dir():  # last, so /api/v1 routes take precedence
        from fastapi.staticfiles import StaticFiles
        app.mount("/", StaticFiles(directory=str(ui_dir), html=True), name="ui")

    return app
