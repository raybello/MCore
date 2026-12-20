"""SW-ORC twin rules for the Phase 3 GPU clearance evaluator, read from their source files at run time (MCORE-265).

Plane: [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) (SW-ORC)

Every value comes from the file that owns it, with ``path:line``:

* ``twin.yaml`` (SW-ORC-R27/R37/R38): pair rules, structure rules, park-cradle floors, shutter band, pair overrides,
  walls, joint margin;
* ``twin/selfcol.py``: the arm self-collision rule (5 mm) and the contact-only rule of links one link apart;
* ARM-INT ``calcs/study.py``: the position-Jacobian singularity floor ``sigma_min >= 0.10 m/rad`` (ARM-INT design
  section 3 / B1; not a twin rule: SW-ORC does not check it);
* ARM-WEE ``calcs/wee_params.py``: the true wafer thickness (0.525 mm mean, 0.550 mm max), used for clearance
  instead of the twin's 0.6 mm prism and the 1.0 mm PhysX contact hull of Phase 2.

The rule *selection* (which rule a moving body has against a static body in a given scene) is a copy of
``mcore_orc.twin.validator.Twin._check_pose`` / ``_structure_rule``. It is written once against an array namespace
(``numpy`` here and in CI, ``torch`` on the GPU), so the GPU evaluator runs exactly the code the unit tests cover.

**This is a training aid.** The authoritative shield is ``mcore_orc.twin`` / ``mcore_twin_native`` (ADR-0025): no
result of this module may let a motion skip the twin. Provisional twin exclusions are refused here
(:func:`load_twin_rules` raises), so the evaluator can never be laxer than the real-cell twin by configuration.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import IntEnum
from pathlib import Path
from typing import Any

import yaml

from .sources import SourcedValue, find_repo_root, repo_constant

TWIN_YAML_REL = "platform/software/units/orchestrator/02-design/orc/mcore_orc/config/twin.yaml"
SELFCOL_REL = "platform/software/units/orchestrator/02-design/orc/mcore_orc/twin/selfcol.py"
ARM_STUDY_REL = "stations/arm-station/units/arm-integration/02-design/calcs/study.py"
WEE_PARAMS_REL = "stations/arm-station/units/wafer-end-effector/02-design/calcs/wee_params.py"

SKIP = -math.inf          # rule value of a pair that is not checked (designed mount contact, seated cradle link)
DISABLED = -1.0e8         # rules at or below this never fail (twin: ``rule > -1e8`` for red)
BOUND_MARGIN_MM = 25.0    # twin: pairs whose box gap exceeds rule + 25 mm report the gap (a lower bound)


class RuleClass(IntEnum):
    """Rule classes reported by the parity check (one per row of the MCORE-265 rule list, plus the twin extras)."""

    ARM_OTHER_STATION = 0
    ARM_OWN_STATION = 1
    TOOL_OTHER_STATION = 2
    TOOL_OWN_STATION = 3
    TOOL_RAISED_LID = 4
    PAIR_RULE = 5             # pair_rules override (PRS-DCK 2 mm; the docking-tool entry disables its pair)
    STRUCT_ARM = 6
    STRUCT_ENC = 7
    STRUCT_DECK = 8
    STRUCT_ELC = 9
    CRADLE_FIT = 10
    CRADLE_ZONE = 11
    WALLS = 12
    DECK = 13
    SELF = 14
    SELF_NEAR = 15
    JOINT_MARGIN = 16
    SHUTTER_BAND = 17
    SIGMA_MIN = 18
    PADDLE_TILT = 19          # rules.wafer_paddle_tilt_deg with a wafer (MCORE-266 Step 0b, owner 2026-12-19)
    SKIPPED = 20


STRUCT_CLASS = {"ARM": RuleClass.STRUCT_ARM, "ENC": RuleClass.STRUCT_ENC, "DECK": RuleClass.STRUCT_DECK,
                "ELC": RuleClass.STRUCT_ELC}


# ------------------------------------------------------------------ YAML with line numbers
def _yaml_lines(text: str) -> dict[tuple[str, ...], int]:
    """Map every mapping key path (tuple of keys; list items as their index) to its 1-based line."""
    out: dict[tuple[str, ...], int] = {}

    def walk(node: Any, path: tuple[str, ...]) -> None:
        if isinstance(node, yaml.MappingNode):
            for k, v in node.value:
                key = path + (str(k.value),)
                out[key] = k.start_mark.line + 1
                walk(v, key)
        elif isinstance(node, yaml.SequenceNode):
            for i, v in enumerate(node.value):
                key = path + (str(i),)
                out[key] = v.start_mark.line + 1
                walk(v, key)

    walk(yaml.compose(text), ())
    return out


@dataclass(frozen=True)
class TwinRules:
    """Every rule the evaluator applies, each a :class:`SourcedValue` (``path:line``)."""

    pair: dict[str, SourcedValue]            # arm_other_station, arm_own_station, ... joint_margin_deg
    structure: dict[str, SourcedValue]       # ARM, ENC, DECK, ELC
    cradle: dict[str, SourcedValue]          # fit_floor, zone_floor, zone_mm, parts, seating
    shutter_band: dict[str, SourcedValue]    # x, clearance
    walls: dict[str, SourcedValue]           # x, y, roof_z, deck_z
    pair_overrides: list[dict[str, Any]]     # {body, unit, rule, source, ref}
    mount_contact: list[dict[str, Any]]      # {bodies, parts}
    self_rule: SourcedValue
    self_near_rule: SourcedValue
    sigma_min: SourcedValue                  # m/rad
    wafer_t: SourcedValue                    # mm
    wafer_t_max: SourcedValue                # mm
    stations: dict[str, str]
    config: dict[str, Any] = field(repr=False)

    def value(self, name: str) -> float:
        """A pair rule value in mm (or degrees for ``joint_margin_deg``)."""
        return float(self.pair[name].value)

    def table(self) -> list[dict[str, Any]]:
        """Source table: every rule value with its ``path:line``."""
        rows: list[dict[str, Any]] = []
        for group, d in (("rules", self.pair), ("structure.rules", self.structure), ("structure.cradle", self.cradle),
                         ("shutter_band", self.shutter_band), ("walls", self.walls)):
            for k, sv in d.items():
                rows.append({"rule": f"{group}.{k}", "value": sv.value, "source": sv.ref})
        for p in self.pair_overrides:
            rows.append({"rule": f"pair_rules[{p['body']} x {p['unit']}]", "value": p["rule"], "source": p["ref"]})
        for name, sv in (("self_rule_mm", self.self_rule), ("self_near_rule_mm", self.self_near_rule),
                         ("sigma_min_m_rad", self.sigma_min), ("wafer_t_mm", self.wafer_t),
                         ("wafer_t_max_mm", self.wafer_t_max)):
            rows.append({"rule": name, "value": sv.value, "source": sv.ref})
        return rows


def load_twin_rules(repo_root: Path | None = None, twin_yaml: Path | None = None) -> TwinRules:
    """Read the twin rules from ``twin.yaml`` and the owning files. Raises if any provisional exclusion is set."""
    root = repo_root or find_repo_root()
    path = twin_yaml or (root / TWIN_YAML_REL)
    rel = TWIN_YAML_REL if twin_yaml is None else str(path)
    text = path.read_text(encoding="utf-8")
    cfg = yaml.safe_load(text)
    lines = _yaml_lines(text)

    def sv(*keys: str) -> SourcedValue:
        node: Any = cfg
        for k in keys:
            node = node[int(k)] if isinstance(node, list) else node[k]
        return SourcedValue(".".join(keys), node, rel, lines[tuple(keys)])

    if cfg.get("provisional_exclusions"):
        raise ValueError(f"twin.yaml provisional_exclusions {sorted(cfg['provisional_exclusions'])}: the GPU "
                         "evaluator applies none (real-cell twin only); remove them or use the SW-ORC twin")
    st = cfg.get("structure") or {}
    cr = st.get("cradle") or {}
    pair = {k: sv("rules", k) for k in ("arm_other_station", "arm_own_station", "arm_walls", "arm_deck",
                                         "tool_other_station", "tool_own_station", "tool_raised_lid",
                                         "joint_margin_deg", "wafer_paddle_tilt_deg")
            if k in (cfg.get("rules") or {})}
    overrides = [dict(p, ref=f"{rel}:{lines[('pair_rules', str(i))]}") for i, p in enumerate(cfg.get("pair_rules", []))]
    return TwinRules(
        pair=pair,
        structure={k: sv("structure", "rules", k) for k in (st.get("rules") or {})},
        cradle={k: sv("structure", "cradle", k) for k in ("fit_floor", "zone_floor", "zone_mm", "parts", "seating")
                if k in cr},
        shutter_band={k: sv("shutter_band", k) for k in ("x", "clearance")},
        walls={k: sv("walls", k) for k in ("x", "y", "roof_z", "deck_z")},
        pair_overrides=overrides,
        mount_contact=list(st.get("mount_contact", [])),
        self_rule=repo_constant(SELFCOL_REL, "SELF_RULE_MM", root),
        self_near_rule=repo_constant(SELFCOL_REL, "NEAR_RULE_MM", root),
        sigma_min=repo_constant(ARM_STUDY_REL, "SMIN_MIN", root),
        wafer_t=repo_constant(WEE_PARAMS_REL, "WAFER_T", root),
        wafer_t_max=repo_constant(WEE_PARAMS_REL, "WAFER_T_MAX", root),
        stations=dict(cfg.get("stations", {})),
        config=cfg,
    )


# The MCORE-265 rule list as written in the Plane item (a summary). twin.yaml wins where they differ.
PLANE_SUMMARY: dict[str, float] = {
    "arm_other_station": 20.0, "arm_own_station": 10.0, "arm_walls": 30.0, "arm_deck": 10.0,
    "tool_other_station": 20.0, "tool_own_station": 3.0, "tool_raised_lid": 10.0, "prs_dck_pair": 2.0,
    "shutter_band_x0": 696.0, "shutter_band_x1": 715.0, "shutter_band_clearance": 10.0,
    "cradle_fit_floor": 1.0, "cradle_zone_floor": 5.0, "joint_margin_deg": 10.0, "sigma_min_m_rad": 0.10,
}


def compare_with_plane(rules: TwinRules) -> list[dict[str, Any]]:
    """Each MCORE-265 summary value against the source, plus the rules the summary does not list."""
    got: dict[str, tuple[float, str]] = {k: (float(v.value), v.ref) for k, v in rules.pair.items()}
    dck = [p for p in rules.pair_overrides if p["unit"] == "PRS-DCK" and p["rule"] > DISABLED]
    got["prs_dck_pair"] = (min(float(p["rule"]) for p in dck), dck[0]["ref"]) if dck else (math.nan, "")
    x = rules.shutter_band["x"]
    got["shutter_band_x0"] = (float(x.value[0]), x.ref)
    got["shutter_band_x1"] = (float(x.value[1]), x.ref)
    got["shutter_band_clearance"] = (float(rules.shutter_band["clearance"].value), rules.shutter_band["clearance"].ref)
    got["cradle_fit_floor"] = (float(rules.cradle["fit_floor"].value), rules.cradle["fit_floor"].ref)
    got["cradle_zone_floor"] = (float(rules.cradle["zone_floor"].value), rules.cradle["zone_floor"].ref)
    got["sigma_min_m_rad"] = (float(rules.sigma_min.value), rules.sigma_min.ref)
    rows = []
    for k, want in PLANE_SUMMARY.items():
        v, ref = got[k]
        rows.append({"rule": k, "plane": want, "source": v, "ref": ref,
                     "status": "same" if math.isclose(v, want) else "DIFFERENT (source wins)"})
    extras = [("structure.rules." + k, float(v.value), v.ref) for k, v in rules.structure.items()]
    extras += [("structure.cradle.zone_mm", float(rules.cradle["zone_mm"].value), rules.cradle["zone_mm"].ref),
               ("selfcol.SELF_RULE_MM", float(rules.self_rule.value), rules.self_rule.ref),
               ("selfcol.NEAR_RULE_MM", float(rules.self_near_rule.value), rules.self_near_rule.ref)]
    if "wafer_paddle_tilt_deg" in rules.pair:   # owner decision 2026-12-19 (MCORE-266), not in the MCORE-265 list
        sv_ = rules.pair["wafer_paddle_tilt_deg"]
        extras.append(("rules.wafer_paddle_tilt_deg", float(sv_.value), sv_.ref))
    extras += [(f"pair_rules[{p['body']} x {p['unit']}]", float(p["rule"]), p["ref"]) for p in rules.pair_overrides
               if not (p["unit"] == "PRS-DCK" and p["rule"] == 2.0)]
    for name, v, ref in extras:
        rows.append({"rule": name, "plane": None, "source": v, "ref": ref, "status": "not in the Plane list (added)"})
    rows.append({"rule": "sigma_min source", "plane": None, "source": float(rules.sigma_min.value),
                 "ref": rules.sigma_min.ref, "status": "ARM-INT pose acceptance, not a twin.yaml rule"})
    return rows


# ------------------------------------------------------------------ static rule tables
@dataclass
class RuleTables:
    """Per (moving body, static body) constants of the rule selection (numpy arrays; convert for torch)."""

    body_names: list[str]
    report_names: list[str]                 # pair key a (vendor link samples report as the link)
    body_is_link: Any                       # [B] bool
    static_keys: list[str]
    static_units: list[str]
    unit_names: list[str]
    static_unit_id: Any                     # [S] int
    station_names: list[str]
    static_station_id: Any                  # [S] int
    struct_rule: Any                        # [S] float, nan if not structure
    struct_class: Any                       # [S] int
    is_cradle: Any                          # [S] bool
    overhead: Any                           # [S] bool (lid above the path: raised-lid rule)
    art_index: Any                          # [S] int, -1 none
    art_names: list[str]
    pair_rule: Any                          # [B, S] float, nan none
    mount_excl: Any                         # [B, S] bool
    seat_excl: Any                          # [B, S] bool (seating link on its own cradle head)
    model_mask: Any                         # [B, S] bool: this body model checks this static body
    deviation: Any                          # [B, S] float: deviations subtracted (body + static)
    values: dict[str, float]


def build_rule_tables(rules: TwinRules, static_meta: list[dict[str, Any]],
                      moving: list[dict[str, Any]]) -> RuleTables:
    """Rule-selection tables for the static bodies of a twin pack and the evaluator's moving body models.

    ``moving`` items: ``{"name", "report", "kind" (link|tool|wafer), "model" (spheres|vendor|mesh), "deviation"}``.
    Sphere link models and vendor face models check every static body but the cradle parts (the twin takes the
    smaller of the two, MCORE-271); vendor edge models check only the cradle parts (the twin's exact link-mesh floor,
    SW-ORC-R37)."""
    import numpy as np

    S, B = len(static_meta), len(moving)
    units = sorted({m["unit"] for m in static_meta})
    stations = sorted({m["station"] for m in static_meta} | set(rules.stations.values()))
    arts = sorted({m["articulation"]["key"] for m in static_meta if m.get("articulation")})
    srules = {k: float(v.value) for k, v in rules.structure.items()}
    struct_rule = np.full(S, np.nan)
    struct_class = np.full(S, int(RuleClass.SKIPPED))
    for i, m in enumerate(static_meta):
        if m["structure"]:
            struct_rule[i] = srules[m["station"]]
            struct_class[i] = int(STRUCT_CLASS.get(m["station"], RuleClass.STRUCT_ARM))
    seating = (rules.cradle.get("seating").value if rules.cradle.get("seating") else {}) or {}
    pair_rule = np.full((B, S), np.nan)
    mount_excl = np.zeros((B, S), bool)
    seat_excl = np.zeros((B, S), bool)
    model_mask = np.ones((B, S), bool)
    dev = np.zeros((B, S))
    by_unit = {(p["body"], p["unit"]): float(p["rule"]) for p in rules.pair_overrides}
    for b, mv in enumerate(moving):
        for s, m in enumerate(static_meta):
            r = by_unit.get((mv["report"], m["key"]), by_unit.get((mv["report"], m["unit"])))
            if r is not None:
                pair_rule[b, s] = r
            if m["mount"] and any(mv["report"] in mc["bodies"] and m["part"] in mc["parts"]
                                  for mc in rules.mount_contact):
                mount_excl[b, s] = True
            if m["cradle"] and mv["report"] in seating.get(m["part"], []):
                seat_excl[b, s] = True
            if mv["model"] == "spheres":
                model_mask[b, s] = not m["cradle"]
            elif mv["model"] == "vendor":
                model_mask[b, s] = bool(m["cradle"])
            elif mv["model"] == "vendorface":
                model_mask[b, s] = not m["cradle"]
            dev[b, s] = float(mv["deviation"]) + float(m["deviation"])
    values = {k: rules.value(k) for k in rules.pair}
    values.update({"fit_floor": float(rules.cradle["fit_floor"].value),
                   "zone_floor": float(rules.cradle["zone_floor"].value),
                   "zone_mm": float(rules.cradle["zone_mm"].value),
                   "self": float(rules.self_rule.value), "self_near": float(rules.self_near_rule.value),
                   "sigma_min": float(rules.sigma_min.value)})
    return RuleTables(
        body_names=[m["name"] for m in moving], report_names=[m["report"] for m in moving],
        body_is_link=np.array([m["kind"] == "link" for m in moving]),
        static_keys=[m["key"] for m in static_meta], static_units=[m["unit"] for m in static_meta],
        unit_names=units, static_unit_id=np.array([units.index(m["unit"]) for m in static_meta]),
        station_names=stations, static_station_id=np.array([stations.index(m["station"]) for m in static_meta]),
        struct_rule=struct_rule, struct_class=struct_class,
        is_cradle=np.array([bool(m["cradle"]) for m in static_meta]),
        overhead=np.array([bool(m.get("articulation") and m["articulation"].get("overhead")) for m in static_meta]),
        art_index=np.array([arts.index(m["articulation"]["key"]) if m.get("articulation") else -1
                            for m in static_meta]),
        art_names=arts, pair_rule=pair_rule, mount_excl=mount_excl, seat_excl=seat_excl, model_mask=model_mask,
        deviation=dev, values=values)


class CradleZone(IntEnum):
    NONE = 0
    APPROACH = 1
    FIT = 2


def select_rules(xp: Any, t: Any, own_mask: Any, art_val: Any, zone: Any, absent_unit: Any,
                 present: Any) -> tuple[Any, Any, Any]:
    """The twin's rule for every (env, moving body, static body): ``(rule [E,B,S], class [E,B,S], checked [E,B,S])``.

    ``t``: :class:`RuleTables` with arrays in namespace ``xp`` (``numpy`` or ``torch``); ``own_mask`` [E, n_station]
    the stations the move serves; ``art_val`` [E, n_art] articulation values (0 closed .. 1 open); ``zone`` [E]
    :class:`CradleZone`; ``absent_unit`` [E, n_unit] units not in the scene (tools on the flange); ``present`` [E, B]
    moving bodies in the scene (tool and wafer state). A copy of ``validator.Twin._check_pose`` and
    ``_structure_rule`` (without provisional exclusions, which :func:`load_twin_rules` refuses)."""
    v = t.values
    own = own_mask[:, t.static_station_id][:, None, :]                                   # [E,1,S]
    link = t.body_is_link[None, :, None]                                                 # [1,B,1]
    if art_val.shape[1]:
        ai = xp.where(t.art_index >= 0, t.art_index, 0)
        lid_up = (t.overhead & (t.art_index >= 0))[None, :] & (art_val[:, ai] > 0.5)     # [E,S]
    else:
        lid_up = t.overhead[None, :] & False
    lid_up = lid_up[:, None, :]
    f = 0.0 * own                                                                        # float [E,1,S]
    base = xp.where(link, xp.where(own, v["arm_own_station"] + f, v["arm_other_station"] + f),
                    xp.where(own, xp.where(lid_up, v["tool_raised_lid"] + f, v["tool_own_station"] + f),
                             v["tool_other_station"] + f))
    cls_base = xp.where(link, xp.where(own, int(RuleClass.ARM_OWN_STATION), int(RuleClass.ARM_OTHER_STATION)),
                        xp.where(own, xp.where(lid_up, int(RuleClass.TOOL_RAISED_LID), int(RuleClass.TOOL_OWN_STATION)),
                                 int(RuleClass.TOOL_OTHER_STATION)))
    has_pair = ~xp.isnan(t.pair_rule)[None]                                              # [1,B,S]
    pr = xp.where(xp.isnan(t.pair_rule), 0.0, t.pair_rule)[None]                       # [1,B,S]
    rule = xp.where(has_pair, pr + 0.0 * base, base)
    cls = xp.where(has_pair, int(RuleClass.PAIR_RULE), cls_base)
    struct = ~xp.isnan(t.struct_rule)[None, None, :]
    z = zone[:, None, None]
    fit = (z == int(CradleZone.FIT)) & t.is_cradle[None, None, :]
    appr = (z == int(CradleZone.APPROACH)) & t.is_cradle[None, None, :]
    sr = xp.where(xp.isnan(t.struct_rule), 0.0, t.struct_rule)[None, None, :]
    srule = xp.where(fit, v["fit_floor"] + 0.0 * rule, xp.where(appr, v["zone_floor"] + 0.0 * rule, sr + 0.0 * rule))
    scls = xp.where(fit, int(RuleClass.CRADLE_FIT),
                    xp.where(appr, int(RuleClass.CRADLE_ZONE), t.struct_class[None, None, :]))
    rule = xp.where(struct, srule, rule)
    cls = xp.where(struct, scls, cls)
    skip = struct & (t.mount_excl[None] | (fit & t.seat_excl[None]))
    checked = present[:, :, None] & ~absent_unit[:, t.static_unit_id][:, None, :] & t.model_mask[None] & ~skip
    rule = xp.where(checked, rule, SKIP)
    cls = xp.where(checked, cls, int(RuleClass.SKIPPED))
    return rule, cls, checked


def status_of(xp: Any, d: Any, rule: Any) -> Any:
    """Twin status: 2 red (contact, ``d <= 0`` and the rule is live), 1 amber (``d < rule``), 0 ok."""
    live = rule > DISABLED
    return xp.where((d <= 0) & live, 2, xp.where(d < rule, 1, 0))


# ------------------------------------------------------------------ cradle zone, legs, joint margin
def on_leg(xp: Any, q_deg: Any, inner: Any, outer: Any, tol_deg: float = 0.05) -> Any:
    """``exclusions.on_leg`` vectorised: q [E,6] on the straight joint segment inner -> outer within tol_deg."""
    d = outer - inner
    v = q_deg - inner
    tt = (v * d).sum(-1) / (d * d).sum()
    dev = xp.amax(xp.abs(v - tt[:, None] * d), -1)
    return (tt >= -1e-6) & (tt <= 1 + 1e-6) & (dev <= tol_deg)


def cradle_zone(xp: Any, q_deg: Any, flange_mm: Any, park_deg: Any, exit_deg: Any, exit_flange_mm: Any,
                zone_mm: float) -> Any:
    """``validator.Twin.cradle_zone`` vectorised: FIT at park (0.5 deg) or on the park exit leg; APPROACH with the
    flange within ``zone_mm`` of its pre-seat position and J1 within 15 deg of park; else NONE."""
    fit = (xp.amax(xp.abs(q_deg - park_deg), -1) <= 0.5) | on_leg(xp, q_deg, park_deg, exit_deg)
    near = ((flange_mm - exit_flange_mm) ** 2).sum(-1) <= zone_mm * zone_mm
    appr = (xp.abs(q_deg[:, 0] - park_deg[0]) <= 15.0) & near
    return xp.where(fit, int(CradleZone.FIT), xp.where(appr, int(CradleZone.APPROACH), int(CradleZone.NONE)))


def joint_margin_deg(xp: Any, q_deg: Any, q_lo_deg: Any, q_hi_deg: Any) -> Any:
    """``kinematics.joint_margin_deg``: smallest distance of any joint to its URDF limit [deg]."""
    return xp.amin(xp.minimum(q_deg - q_lo_deg, q_hi_deg - q_deg), -1)


def self_pairs(links: list[str], tool_bodies: list[str], mounted_on: dict[str, str]) -> list[tuple[str, str, bool]]:
    """``selfcol.SelfCheck.pairs``: (a, b, near) for non-adjacent links and every tool body against the links it is
    not mounted on; ``near`` = links one link apart (contact-only rule)."""
    out = []
    for i, a in enumerate(links):
        for j in range(i + 2, len(links)):
            out.append((a, links[j], j - i == 2))
    for tb in tool_bodies:
        out += [(ln, tb, False) for ln in links if mounted_on.get(tb) != ln]
    return out
