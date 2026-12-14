# ARM-INT calcs

Python 3.12+, numpy only. Run from this folder:

    python3 arm_calcs.py > arm_calcs_output.txt          # 15-25 min on a laptop (pose study with IK)

| File | Content |
|---|---|
| `arm_model.py` | B601-DM kinematics from the vendor URDF (joint origins, axes, limits, masses verbatim), FK, damped-least-squares IK, tool definitions (fork, changer, nozzle), link point clouds, clearance, gravity torques, base moment |
| `reach.py` | vectorised FK used for reach maps and IK seeds |
| `scene.py` | bench model in the deck frame: PRS (PRS-MFR rev. B, PRS-DCK, PRS-OPT envelope), station bodies, enclosure walls, every hand-off target, riser height, PRS axis, dock-plate offset |
| `study.py` | sampled joint-space map, map-seeded IK, pose scoring (acceptance limits), approach / release / retreat sequence |
| `arm_calcs.py` | sections A–K (see its docstring); writes `poses_draft.yaml` and `data/park.json` |
| `arm_calcs_output.txt` | last run |
| `poses_draft.yaml` | solved joint angles per station and pose: the seed of `config/poses.yaml` (R04) |
| `data/b601dm_collision_points.csv` | the vendor collision meshes downsampled to 8 mm voxels (centroid + radius), per link frame |
| `data/make_points.py` | regenerates the point-cloud CSV from the vendor meshes |
| `data/park.json` | park pose and park-rest contact point, read by `../cad/arm_int_cad.py` |

## Sources
* Arm: https://github.com/Seeed-Projects/reBot-DevArm at commit `99255f66f2667e8dd6cf914a09253947290d26e3`:
  `Rebot_Arm_description/DM/urdf/ReBot_Arm_DM.urdf`, `Rebot_Arm_description/DM/meshes/collision/*.STL`,
  `hardware/reBot_B601_DM/Metal_Parts/02_FLANGE.step`, `02_Gripper_Connector_A.step` (interface F), README
  (payload 1.5 kg, reach 767 mm, ~4.5 kg, repeatability < ±0.2 mm, DC 24 V, Python SDK / ROS 2). Hardware
  CERN-OHL-W-2.0, SDK Apache-2.0.
* `data/b601dm_collision_points.csv` regeneration: `python3 data/make_points.py <mesh dir> > data/b601dm_collision_points.csv`
  (8 mm voxels, centroid + largest vertex-to-centroid distance per voxel; reproduces the committed file exactly).
* Bench: plan.md v1.2 3.1; ICD-01 1.3/1.5; ICD-03 3.2–3.4; ICD-08 8.2; PRS-MFR rev. B design (PR #30: granite top
  103.0 mm above the deck, columns, bridge plate, tray); PRS-DCK design (PR #28: dock bar, plate at H_w + 49.5,
  release force, Ø60 master); FRM-BAS design (pedestal, C6, C10); ADR-0017 (riser ≤ 0.8 kg); mass roll-up v1.1.

## Method and limits
* Collision model: every station is an axis-aligned box. Arm links are their collision-mesh point clouds plus the
  voxel radius; tools are point sets with a radius. This is conservative for boxes that fill a station's whole
  footprint; each unit replaces its box with its real envelope when its design exists.
* A pose passes when it has ≥ 10° to every URDF limit, ≥ 20 mm to other stations, ≥ 10 mm to the station served,
  ≥ 30 mm to the enclosure walls and σ_min ≥ 0.10 m/rad, at the hand-off and at its approach, release and retreat.
* Paths between poses are not planned here; the driver interpolates in joint space with the keep-out check
  (design §5 R02), and `img/arm_paths.gif` shows the straight joint-space paths for illustration.
