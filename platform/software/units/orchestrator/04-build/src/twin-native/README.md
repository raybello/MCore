# twin-native: C++ / Coal digital-twin checker (SW-ORC, MCORE-54)

Port of the hot path of `mcore_orc.twin` (`check_path`, `check_pose`, `placed_moving` and its forward kinematics,
`pose_ok`, the edge check and `rrt_connect`) to C++ with the [Coal](https://github.com/coal-library/coal) library.

**Status: opt-in. The engine still uses the Python checker**, which stays the reference and the safety gate.
Switching the engine over is a separate change that needs the owner's review.

```bash
pip install -e ".[dev]"          # needs a C++17 compiler; Coal, Eigen and Boost come from wheels
pytest                           # parity with the Python checker, and collision cases
python bench/run_bench.py        # about 15 minutes; writes bench/results.json
python bench/plot.py             # charts into ../../img/
```

```python
from mcore_twin_native import NativeTwin
native = NativeTwin(twin)        # twin: mcore_orc.twin.validator.Twin
result = native.check_path(path_deg, tool="fork", wafer=True)
```

`NativeTwin(twin, prune=False)` is the straight port; the default stops each distance query once it can no longer
change the result (the path minimum of that pair, or "closer than the rule"). `threads=N` splits a path's samples.

Results and limits: `../../twin-native-benchmark.md`.
