# Phase 1 · 100-Pose FK & Articulated Mechanism Parity Report

- **Plane:** [MCORE-263](https://plane.raybello.com/voltpak/browse/MCORE-263/) (SW-ORC)
- **Timestamp (UTC):** `2026-12-18T09:22:23Z`
- **Git SHA:** `25cd4a9e7a0e77702ea60945f5fec9574edcb95e`
- **Transits Geometry Hash:** `aab1dd43ebfb2bd8` (`aab1dd43ebfb2bd8406b6082ed207b49d8af246aca3490c48d0dc501da82876f`)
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
- **Max Position Error:** **`0.000498 mm`**
- **Max Orientation Error:** **`0.000008 deg`**

| Mechanism | Type | Target Stroke | Max Pos Err (mm) | Max Ori Err (deg) | Status |
|---|---|---|---:|---:|---|
| `CTS-SPN.lid` | prismatic | +55.0 mm (+Z) | `0.000498` | `0.000004` | **PASS** |
| `WET-BNC.lid` | prismatic | +65.0 mm (+Z) | `0.000376` | `0.000004` | **PASS** |
| `CUR-HOT.lid` | revolute | +85.0 deg (+Y @ +X edge) | `0.000006` | `0.000008` | **PASS** |
| `WET-EXH.shutter` | prismatic | +90.0 mm (+Z) | `0.000362` | `0.000005` | **PASS** |
