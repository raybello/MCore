# twin-native: C++ / Coal digital-twin checker (SW-ORC, MCORE-54)

Port of the hot path of `mcore_orc.twin` (`check_path`, `check_pose`, `placed_moving` and its forward kinematics,
`pose_ok`, the edge check and `rrt_connect`) to C++ with the [Coal](https://github.com/coal-library/coal) library.

**Status: the engine still uses the Python checker**, which stays the reference and the safety gate. The engine flag
`MCORE_ORC_TWIN_CHECKER` (default `python`) can run this checker beside it (`shadow`: any disagreement refuses the
motion) or instead of it (`native`: only after its own owner review).

```bash
pip install -e ".[dev]"            # needs a C++17 compiler; Coal, Eigen and Boost come from wheels (Linux, macOS)
pytest                             # parity with the Python checker, collision cases, shadow mode
python bench/reference.py          # record the TV-1 corpus and the Python answers once (bench/.cache/)
python bench/compare.py --threads 3          # time a variant on the corpus, compare all 531 calls
python bench/near_contacts.py                # randomised parity / safety set near contacts
python bench/shadow_runs.py e2e-smoke tv1    # whole simulated runs in shadow mode
```

```python
from mcore_twin_native import NativeTwin, differences, never_less
native = NativeTwin(twin, threads=None)  # twin: mcore_orc.twin.validator.Twin; None = sized to the cores
result = native.check_path(path_deg, tool="fork", wafer=True)
```

Variants (all give the same results): `prune=False` the straight port; `by_pose=True` the pose-by-pose early exit
first measured in PR #82; the default walks the path pair by pair with each pair's early exit, a persistent query
memo (`memo=False` turns it off) and `threads` threads.

Results and limits: `../../twin-native-benchmark.md`.
