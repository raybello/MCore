# Phase 1 · 100-Pose FK & Articulated Mechanism Parity Report

- **Plane:** [MCORE-263](https://plane.raybello.com/voltpak/browse/MCORE-263/) (SW-ORC)
- **Timestamp (UTC):** `2026-12-22T20:00:14Z`
- **Git SHA:** `583a6d2eb78064de29bc1cd3db18c92d569273b1`
- **Transits Geometry Hash:** `a4c935d2cd3b07d5` (`a4c935d2cd3b07d51f3eb56c526d05f9ce1b680f49a5a6eaf2062fbab77d132e`)
- **Overall Result:** **PASS**

## 1. 100-Pose reBot B601-DM + ARM-WEE Forward Kinematics Parity

Compared **100 random valid joint configurations** (seed `263`, within soft limits) in Isaac Sim 5.1 PhysX 5 against `arm_model.py` and `mcore_isaac_rl.kinematics_ref`.

- **Pass Rate:** **100/100**
- **Max Position Error:** **`0.000847 mm`** (limit `<= 0.10 mm`)
- **Max Orientation Error:** **`0.000106 deg`** (limit `<= 0.05 deg`)
- **Direct `arm_model.py` Cross-Check Max Diff:** **`0.000000 mm`**

| Body / Frame | Max Pos Err (mm) | Mean Pos Err (mm) | Max Ori Err (deg) | Mean Ori Err (deg) | Status |
|---|---:|---:|---:|---:|---|
| `base_link` | `0.000012` | `0.000012` | `0.000010` | `0.000010` | **PASS** |
| `link1` | `0.000086` | `0.000060` | `0.000040` | `0.000015` | **PASS** |
| `link2` | `0.000149` | `0.000075` | `0.000071` | `0.000028` | **PASS** |
| `link3` | `0.000320` | `0.000176` | `0.000074` | `0.000033` | **PASS** |
| `link4` | `0.000597` | `0.000237` | `0.000065` | `0.000033` | **PASS** |
| `link5` | `0.000607` | `0.000264` | `0.000078` | `0.000038` | **PASS** |
| `link6` | `0.000664` | `0.000269` | `0.000097` | `0.000052` | **PASS** |
| `flange` | `0.000677` | `0.000285` | `0.000097` | `0.000052` | **PASS** |
| `wee_pad_center` | `0.000847` | `0.000368` | `0.000106` | `0.000053` | **PASS** |

## 2. Articulated Station Mechanisms (`twin.yaml` 0.0 -> 0.5 -> 1.0 Parity)

- **Mechanisms Passed:** **4/4**
- **Max Position Error:** **`0.000483 mm`**
- **Max Orientation Error:** **`0.000016 deg`**

| Mechanism | Type | Target Stroke | Max Pos Err (mm) | Max Ori Err (deg) | Status |
|---|---|---|---:|---:|---|
| `CTS-SPN.lid` | prismatic | +55.0 mm (+Z) | `0.000483` | `0.000005` | **PASS** |
| `WET-BNC.lid` | prismatic | +65.0 mm (+Z) | `0.000399` | `0.000003` | **PASS** |
| `CUR-HOT.lid` | revolute | +85.0 deg (+Y @ +X edge) | `0.000068` | `0.000016` | **PASS** |
| `WET-EXH.shutter` | prismatic | +90.0 mm (+Z) | `0.000367` | `0.000006` | **PASS** |
