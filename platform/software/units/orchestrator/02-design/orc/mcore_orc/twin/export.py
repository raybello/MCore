"""What the SW-UI 3D view needs from the twin (SW-UI-R05, R08; Plane: MCORE-57): the exact bodies the twin checks.

* `arm_model(twin)`: every moving body (6 link hulls, changer/tool bodies, fork neck, tines, wafer) as a triangle mesh
  in its own body frame (mm), so the app draws what the collision check uses and a violation's body name (`link4`,
  `fork-tines`) is the name of a mesh in the app.
* `body_poses(twin, q, tool, wafer)`: the 4x4 bench-frame pose of each moving body for joint angles q; streamed in
  every `/ws/state` frame, so the app never computes kinematics itself.
* `unit_glb(geo, unit)`: one unit's parts as loaded from the current unit exports (bench mm, Z up, already placed, one
  node per part named as in the dry-run results, PBR colour from `00-program/layout/materials.yaml`), for every unit,
  also those that only have a STEP cache or an envelope. `display_geometry()` loads them without the simulation
  exclusions, so the view shows every part (an excluded part is only skipped by the checks).
* `tool_mounts(twin)`: per tool, the bench-frame flange pose at its parking place (rack slot or PRS dock, from the
  coupling path the engine uses), so the app draws the tool's own model rigidly on the flange while it is coupled.
* `articulations(twin)`: each lid / shutter with the parts it moves and its pivot, resolved here so the app applies
  `value` x the motion without pattern matching.
* `seats()`: bench-frame wafer seat points and headings for drawing wafers at their locations.

Display only: the app never uses these to decide anything (SW-UI-R07, R15).
"""
from __future__ import annotations

import numpy as np

from .. import kinematics as K


def _mesh(v: np.ndarray, f: np.ndarray) -> dict:
    return {"vertices": np.round(np.asarray(v, float), 3).reshape(-1).tolist(),
            "faces": np.asarray(f, int).reshape(-1).tolist()}


def arm_model(twin) -> dict:
    bodies = {}
    for b in twin.links:
        bodies[b.name] = {"kind": b.kind, **_mesh(b.local_verts, b.local_faces)}
    for b in list(twin.tools.values()) + [twin.neck, twin.tines, twin.wafer]:
        bodies[b.name] = {"kind": b.kind, **_mesh(b.local_verts, b.local_faces)}
    return {
        "frame": "body frames, mm; poses per /ws/state frame in arm.bodies (bench mm, Z up, row-major 4x4)",
        "joints": [{"name": f"J{i + 1}", "limits_deg": [round(float(lo) / K.D2R, 2), round(float(hi) / K.D2R, 2)],
                    "soft_margin_deg": round(K.SOFT_MARGIN / K.D2R, 2)}
                   for i, (lo, hi) in enumerate(zip(K.Q_LO, K.Q_HI))],
        "park_deg": list(K.PARK_DEG),
        "bodies": bodies,
        "source": "ARM-INT collision points (hulls grown by the voxel radius), ARM-ATC changer, ICD-03 tines",
    }


def body_poses(twin, q_deg, tool: str | None, wafer: bool) -> dict[str, list[float]]:
    return {b.name: np.round(m, 3).reshape(-1).tolist() for b, m in twin.placed_moving(q_deg, tool, wafer)}


def articulations(twin) -> dict:
    out = {}
    for key, a in twin.cfg.get("articulations", {}).items():
        bodies = [b for b in twin.static if b.articulation == key]
        if not bodies:
            continue
        parts = sorted({n for b in bodies for n in b.part_of_face})
        entry = {"unit": a["unit"], "parts": parts}
        if "translate" in a:
            entry["translate"] = [float(x) for x in a["translate"]]
        if "rotate_y_deg" in a:
            v = np.vstack([b.verts for b in bodies])
            entry["rotate_y_deg"] = float(a["rotate_y_deg"])
            x_piv = float(v[:, 0].max()) if a.get("hinge_side") == "max" else float(v[:, 0].min())
            entry["pivot"] = [x_piv, 0.0, float(a.get("hinge_z", v[:, 2].max()))]
        out[key] = entry
    return out


_DISPLAY: dict = {}


def display_geometry():
    """Every unit's current CAD export as the twin loads it, without the simulation exclusions (loaded once)."""
    if "geo" not in _DISPLAY:
        from .geometry import load_cell
        _DISPLAY["geo"] = load_cell()
    return _DISPLAY["geo"]


def _materials() -> dict:
    if "mat" not in _DISPLAY:
        import yaml

        from .. import paths
        p = paths.repo_root() / "00-program" / "layout" / "materials.yaml"
        _DISPLAY["mat"] = yaml.safe_load(p.read_text()) if p.exists() else {}
    return _DISPLAY["mat"]


def part_look(unit: str, name: str) -> dict:
    """Colour, opacity, metallic, roughness of a part: first materials.yaml pattern on "<UNIT>/<part>" (as
    tools/render.py), the `envelope` look for envelope boxes, else `default`."""
    import fnmatch

    m = _materials()
    lib, base = m.get("library") or {}, dict(m.get("default") or {})
    if name.endswith(" envelope"):
        base.update(m.get("envelope") or {})
        return base
    for pattern, spec in (m.get("parts") or {}).items():
        if fnmatch.fnmatchcase(f"{unit}/{name}", pattern):
            base.update(lib.get(spec, {}) if isinstance(spec, str) else (spec or {}))
            break
    return base


def unit_glb(geo, unit: str) -> bytes | None:
    import trimesh
    from trimesh.visual.material import PBRMaterial

    parts = [p for p in geo.parts if p.unit == unit]
    if not parts:
        return None
    scene = trimesh.Scene()
    for p in parts:
        look = part_look(unit, p.name)
        c = str(look.get("colour", "#9EA3A8")).lstrip("#")
        rgba = [int(c[i:i + 2], 16) for i in (0, 2, 4)] + [round(255 * float(look.get("opacity", 1.0)))]
        mat = PBRMaterial(name=str(look.get("material", "unspecified")), baseColorFactor=rgba,
                          metallicFactor=float(look.get("metallic", 0.0)),
                          roughnessFactor=float(look.get("roughness", 0.6)),
                          alphaMode="BLEND" if rgba[3] < 255 else "OPAQUE")
        mesh = trimesh.Trimesh(p.verts, p.faces, process=False,
                               visual=trimesh.visual.TextureVisuals(material=mat))
        scene.add_geometry(mesh, node_name=p.name, geom_name=p.name)
    return bytes(scene.export(file_type="glb"))


def seats() -> dict[str, dict]:
    from ..poses import _seat, handoffs

    out = {}
    for station, h in handoffs().items():
        if station == "WIO-CAS" and isinstance(h.get("z_s"), list):
            for i in range(len(h["z_s"])):
                p, hd, _ = _seat(station, i + 1)
                out[f"WIO-CAS:{i + 1}"] = {"xyz": K.to_bench(p / 1000.0).round(2).tolist(), "heading_deg": hd}
            continue
        try:
            p, hd, _ = _seat(station)
        except (TypeError, ValueError):
            continue
        out[station] = {"xyz": K.to_bench(p / 1000.0).round(2).tolist(), "heading_deg": hd}
    return out


def tool_mounts(twin) -> dict[str, dict]:
    """Flange pose (bench mm, row-major 4x4) at each tool's parking place: the end of the latched descent of the
    coupling path (`poses.tool_path(where, "couple")`). Tool on the flange at time t = flange(t) x inv(this) x the
    parked model. Display only."""
    from ..poses import tool_path

    off = np.eye(4)
    off[2, 3] = K.DECK_TOP_Z
    out = {}
    for name, tu in (twin.cfg.get("tool_units") or {}).items():
        where = "PRS-DCK" if tu["at"] == "DOCK" else tu["at"]
        plan = tool_path(where, "couple")
        seg = next((s for s in plan.segments if s.speed == "dock"), None) if plan.ok else None
        if seg is None:
            continue
        fl = off @ K.flange(K.rad(seg.q[-1]))
        fl[:3, 3] *= 1000.0
        out[name] = {"unit": tu["unit"], "at": tu["at"], "flange_at_park": np.round(fl, 4).reshape(-1).tolist()}
    return out


def rigid_followers(twin) -> dict:
    """Unit parts that are modelled in the arm's park pose (ARM-INT: the B601-DM links; ARM-ATC: the changer on the
    flange) and must follow a moving body in the view: part pose(t) = body(t) x inv(body at park) (display only).
    `hidden`: reference envelopes that duplicate another unit's real model."""
    ref = body_poses(twin, list(K.PARK_DEG), "fork", False)
    geo = display_geometry()
    names = {u: [p.name for p in geo.parts if p.unit == u] for u in ("ARM-INT", "ARM-ATC")}
    follow = []
    for i in range(1, 7):
        parts = [n for n in names["ARM-INT"] if n.startswith(f"B601-DM link{i} ")]
        if parts:
            follow.append({"unit": "ARM-INT", "parts": parts, "body": f"link{i}", "ref": ref[f"link{i}"]})
    if names["ARM-ATC"]:
        follow.append({"unit": "ARM-ATC", "parts": names["ARM-ATC"], "body": "flange", "ref": ref["tool-fork"]})
    hidden = [{"unit": "ARM-INT", "parts": [n for n in names["ARM-INT"] if "(ref envelope)" in n]}]
    return {"follow": follow, "hidden": hidden, "park_deg": list(K.PARK_DEG)}
