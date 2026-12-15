"""Recipe loading and the scheduler (SW-ORC-R02, R10, R13).

A recipe is YAML validated against `schemas/recipe.schema.json` and then step by step against each action's schema.
`schedule()` expands it for the cassette slots into one step list. With `pipeline.interleave` it runs wafer N+1's
front segment (load … soft bake, then back to its slot) after wafer N's mid segment (… placed in WET), so that the
soft bake of wafer N+1 comes before the cure of wafer N (SW-ORC-R10; the plate goes 115 → 150 °C, 2.9 min, instead
of cure → soft bake, 11.4 min). It checks that rule on the result and resolves `@current` with a shadow model.
"""
from __future__ import annotations

import hashlib
import itertools
import json
from dataclasses import dataclass
from pathlib import Path

import jsonschema
import yaml

from .actions import ACTIONS, PlanCtx, shadow
from .engine import SequenceError, validate_steps

HERE = Path(__file__).resolve().parent
SCHEMAS = HERE / "schemas"
RECIPES = HERE / "recipes"


def schema(name: str) -> dict:
    return json.loads((SCHEMAS / f"{name}.schema.json").read_text())


@dataclass
class Recipe:
    name: str
    version: str
    data: dict
    text: str

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.text.encode()).hexdigest()


def parse_recipe(text: str) -> Recipe:
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as e:
        raise SequenceError([{"path": "$", "reason": f"YAML: {e}"}]) from e
    errs = [{"path": "$" + "".join(f"[{p}]" if isinstance(p, int) else f".{p}" for p in e.absolute_path),
             "reason": e.message} for e in jsonschema.Draft202012Validator(schema("recipe")).iter_errors(data)]
    if errs:
        raise SequenceError(errs)
    probe = [dict(s, args=_fill(s.get("args", {}), 1, "WIO-CAS")) for s in data.get("start", []) + data["flow"]]
    try:
        validate_steps(probe)
    except SequenceError as e:
        raise SequenceError([dict(x, path=x["path"].replace("steps", "flow")) for x in e.errors]) from e
    return Recipe(data["name"], data["version"], data, text)


def load_recipe(name: str) -> Recipe:
    return parse_recipe((RECIPES / f"{name}.yaml").read_text())


def list_recipes() -> list[dict]:
    out = []
    for p in sorted(RECIPES.glob("*.yaml")):
        r = parse_recipe(p.read_text())
        out.append({"name": r.name, "version": r.version, "title": r.data.get("title", ""),
                    "status": r.data.get("status", "draft"), "sha256": r.sha256, "steps": len(r.data["flow"])})
    return out


def _fill(args: dict, slot: int, current: str | None):
    out = {}
    for k, v in args.items():
        if v == "{slot}":
            v = slot
        elif v == "@current":
            v = current
        out[k] = v
    return out


def _where(model, wid: str) -> tuple[str, int | None]:
    loc = model.wafers[wid].location
    if loc.startswith("WIO-CAS:"):
        return "WIO-CAS", int(loc.split(":")[1])
    return loc, None


def schedule(recipe: Recipe, slots: list[int], cell, lot_d_mm: float = 100.0) -> list[dict]:
    """Expand a recipe for the given cassette slots into one step list (dry-planned on a shadow model)."""
    data = recipe.data
    m = shadow(cell.model)
    m.load_cassette(slots)
    wid = {s: f"W{s:02d}" for s in slots}
    steps: list[dict] = []

    def emit(raw: dict, slot: int | None) -> None:
        args = dict(raw.get("args", {}))
        cur = None
        if slot is not None:
            st, sl = _where(m, wid[slot])
            cur = st
            if args.get("from") == "@current" and sl is not None:
                args["slot"] = sl
            if raw["action"] == "transfer" and args.get("to") == "WIO-CAS":
                args.setdefault("to_slot", slot)
        args = _fill(args, slot or 0, cur)
        step = {"id": (f"{wid[slot]}.{raw.get('id', raw['action'])}" if slot else raw.get("id", raw["action"])),
                "action": raw["action"], "args": args, "pre": raw.get("pre", []), "post": raw.get("post", []),
                "wafer": wid.get(slot) if slot else None, "label": raw.get("label", raw["action"])}
        ACTIONS[step["action"]].plan(PlanCtx(None, m, lot_d_mm=lot_d_mm), step["args"])
        steps.append(step)

    seg = {k: [s for s in data["flow"] if s.get("segment", "front") == k] for k in ("front", "mid", "back1", "back2")}
    for raw in data.get("start", []):
        emit(raw, None)
    inter = (data.get("pipeline") or {}).get("interleave", False)
    if not inter or len(slots) == 1:
        for s in slots:
            for raw in data["flow"]:
                emit(raw, s)
    else:
        park = {"action": "transfer", "id": "park_in_slot", "args": {"from": "@current", "to": "WIO-CAS"}}
        first = slots[0]
        for raw in seg["front"] + seg["mid"]:
            emit(raw, first)
        prev = first
        for s in slots[1:]:
            for raw in seg["front"]:
                emit(raw, s)
            emit(park, s)
            for raw in seg["back1"]:
                emit(raw, prev)
            for raw in seg["mid"]:
                emit(raw, s)
            for raw in seg["back2"]:
                emit(raw, prev)
            prev = s
        for raw in seg["back1"] + seg["back2"]:
            emit(raw, prev)
        check_one_hotplate(steps)
    return validate_steps(steps)


def check_one_hotplate(steps: list[dict]) -> None:
    """SW-ORC-R10: the soft bake of wafer N+1 runs before the cure of wafer N."""
    bakes = [s["wafer"] for s in steps if s["action"] == "soft_bake"]
    cures = {s["wafer"]: i for i, s in enumerate(steps) if s["action"] == "cure"}
    sb_idx = {s["wafer"]: i for i, s in enumerate(steps) if s["action"] == "soft_bake"}
    for a, b in itertools.pairwise(bakes):
        if a in cures and not sb_idx[b] < cures[a]:
            raise SequenceError([{"path": "schedule", "reason": f"soft bake of {b} must run before the cure of {a}"}])
