"""What the SW-UI 3D view needs from the twin (SW-UI-R05, R08; Plane: MCORE-57): the exact bodies the twin checks.

* `arm_model(twin)`: every moving body (6 link hulls, changer/tool bodies, fork neck, tines, wafer) as a triangle mesh
  in its own body frame (mm), so the app draws what the collision check uses and a violation's body name (`link4`,
  `fork-tines`) is the name of a mesh in the app.
* `body_poses(twin, q, tool, wafer)`: the 4x4 bench-frame pose of each moving body for joint angles q; streamed in
  every `/ws/state` frame, so the app never computes kinematics itself.
* `unit_glb(geo, unit)`: one unit's parts as the twin loaded them (bench mm, Z up, already placed, one node per part
  named as in the dry-run results), for every unit, also those that only have a STEP cache or an envelope.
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
            entry["pivot"] = [float(v[:, 0].min()), 0.0, float(a.get("hinge_z", v[:, 2].max()))]
        out[key] = entry
    return out


def unit_glb(geo, unit: str) -> bytes | None:
    import trimesh

    parts = [p for p in geo.parts if p.unit == unit]
    if not parts:
        return None
    scene = trimesh.Scene()
    for p in parts:
        scene.add_geometry(trimesh.Trimesh(p.verts, p.faces, process=False), node_name=p.name, geom_name=p.name)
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
