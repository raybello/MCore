"""High-fidelity reBot B601-DM visual model for the SW-UI 3D view (owner review 2026-12-15).

Source: Seeed-Projects/reBot-DevArm @ 99255f66f2667e8dd6cf914a09253947290d26e3 (the commit ARM-INT and SW-ORC take the
URDF joints from), `Rebot_Arm_description/DM/meshes/visual/colored_<link>_<material>.stl`, licence CERN-OHL-W-2.0
(file LICENSE of that repository; copied next to the output). The URDF visual origins are all zero, so each mesh is in
its URDF link frame, which is the frame of the twin's link body (`mcore_orc.kinematics.fk_frames`). The app poses each
link with the `arm.bodies` pose SW-ORC streams; base_link is derived from link1 (joint 1 origin and angle).

Output: app/public/models/rebot-b601-dm.glb (millimetres, nodes "<link>/<material>", PBR colours from the URDF
materials), decimated to TARGET_FRACTION of the vendor triangle count, and REBOT-LICENSE.txt.
Run with the shared venv: /Users/raybello/.venvs/mcore-cad/bin/python calcs/arm_visual.py
(needs trimesh + fast_simplification; downloads ~25 MB once into calcs/.rebot_cache/, not committed).
"""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path

import numpy as np
import trimesh
from trimesh.visual.material import PBRMaterial

SHA = "99255f66f2667e8dd6cf914a09253947290d26e3"
RAW = f"https://raw.githubusercontent.com/Seeed-Projects/reBot-DevArm/{SHA}/"
BASE = "Rebot_Arm_description/DM/meshes/visual/"
HERE = Path(__file__).resolve().parent
CACHE = HERE / ".rebot_cache"
OUT_DIR = HERE.parent / "app" / "public" / "models"
OUT = OUT_DIR / "rebot-b601-dm.glb"
TARGET_FRACTION = 0.30

# URDF <material> colours (ReBot_Arm_DM.urdf lines 21-31) and finishes for PBR
MATERIALS = {
    "seeed_yellow": ((0.73, 0.84, 0.12), 0.0, 0.5),
    "matte_black": ((0.066667, 0.074510, 0.070588), 0.0, 0.75),
    "hardware_black": ((0.019608, 0.027451, 0.023529), 0.3, 0.5),
    "anodized_grey": ((0.831373, 0.847059, 0.831373), 0.6, 0.35),
    "silver_trim": ((0.878431, 0.890196, 0.874510), 0.8, 0.3),
}
LINKS = {
    "base_link": ["silver_trim", "hardware_black", "matte_black"],
    "link1": ["matte_black", "hardware_black", "anodized_grey"],
    "link2": ["seeed_yellow", "matte_black", "hardware_black", "anodized_grey"],
    "link3": ["seeed_yellow", "matte_black", "hardware_black", "anodized_grey"],
    "link4": ["seeed_yellow", "matte_black", "hardware_black", "anodized_grey"],
    "link5": ["matte_black", "hardware_black", "anodized_grey"],
    "link6": ["matte_black", "hardware_black"],
}


def fetch(rel: str) -> Path:
    p = CACHE / rel
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(RAW + rel, timeout=60) as r:  # noqa: S310 - pinned public source
            p.write_bytes(r.read())
    return p


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    scene = trimesh.Scene()
    n_in = n_out = 0
    for link, mats in LINKS.items():
        for m in mats:
            mesh = trimesh.load(fetch(f"{BASE}colored_{link}_{m}.stl"), force="mesh")
            n_in += len(mesh.faces)
            target = max(200, int(len(mesh.faces) * TARGET_FRACTION))
            if len(mesh.faces) > target:
                mesh = mesh.simplify_quadric_decimation(face_count=target)
            mesh.apply_scale(1000.0)  # metres -> mm (the bench frame of the app)
            n_out += len(mesh.faces)
            rgb, metal, rough = MATERIALS[m]
            mesh.visual = trimesh.visual.TextureVisuals(material=PBRMaterial(
                name=m, baseColorFactor=[*(round(c * 255) for c in rgb), 255], metallicFactor=metal,
                roughnessFactor=rough))
            scene.add_geometry(mesh, node_name=f"{link}/{m}", geom_name=f"{link}/{m}")
    OUT.write_bytes(scene.export(file_type="glb"))
    (OUT_DIR / "REBOT-LICENSE.txt").write_text(
        "reBot B601-DM visual meshes: Seeed-Projects/reBot-DevArm @ " + SHA + "\n"
        "Rebot_Arm_description/DM/meshes/visual/, decimated to "
        f"{TARGET_FRACTION:.0%} of the triangles and scaled to mm by calcs/arm_visual.py (SW-UI, MCORE-57).\n"
        "Licensed under the CERN Open Hardware Licence Version 2 - Weakly Reciprocal (CERN-OHL-W-2.0):\n"
        "https://ohwr.org/cern_ohl_w_v2.txt\n\n" + fetch("LICENSE").read_text())
    bb = scene.bounds
    print(json.dumps({"triangles_in": n_in, "triangles_out": n_out, "bytes": OUT.stat().st_size,
                      "bounds_mm": np.round(bb, 1).tolist()}))


if __name__ == "__main__":
    main()
