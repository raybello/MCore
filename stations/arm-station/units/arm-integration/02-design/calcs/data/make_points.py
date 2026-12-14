#!/usr/bin/env python3
"""Regenerate b601dm_collision_points.csv from the vendor collision meshes (numpy only).

    python3 make_points.py <dir with base_link.STL ... link6.STL> > b601dm_collision_points.csv

Meshes: Seeed-Projects/reBot-DevArm @ 99255f66f2667e8dd6cf914a09253947290d26e3,
Rebot_Arm_description/DM/meshes/collision/ (CERN-OHL-W-2.0).
"""
import struct
import sys
from pathlib import Path

import numpy as np

VOX = 0.008
d = Path(sys.argv[1])
print("# reBot B601-DM collision-mesh point clouds, voxel-downsampled to 8 mm (centroid per voxel), in each link frame (m).")
print("# Source: Seeed-Projects/reBot-DevArm @ 99255f66f2667e8dd6cf914a09253947290d26e3, "
      "Rebot_Arm_description/DM/meshes/collision/*.STL (CERN-OHL-W-2.0).")
print("# Regenerate: python3 make_points.py <mesh dir>. r_vox = max distance from a mesh vertex to its voxel centroid.")
print("link,x,y,z,r_vox")
for n in ["base_link", "link1", "link2", "link3", "link4", "link5", "link6"]:
    b = (d / f"{n}.STL").read_bytes()
    cnt = struct.unpack("<I", b[80:84])[0]
    a = np.frombuffer(b[84:84 + cnt * 50], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
    v = np.unique(a["v"].reshape(-1, 3).astype(float).round(5), axis=0)
    keys, inv = np.unique(np.floor(v / VOX).astype(int), axis=0, return_inverse=True)
    inv = inv.ravel()
    for i in range(len(keys)):
        p = v[inv == i]
        c = p.mean(0)
        print(f"{n},{c[0]:.4f},{c[1]:.4f},{c[2]:.4f},{np.max(np.linalg.norm(p - c, axis=1)):.4f}")
