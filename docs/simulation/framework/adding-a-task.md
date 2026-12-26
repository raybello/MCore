---
title: Adding a new task
description: Register a new RL task with register_task using a worked paddle-vacuum robustness example.
---

# Adding a new task

Extend `mcore-rl` to a second RL task — such as paddle-vacuum robustness or precision hand-off recovery — by adding one Python task module, one experiment YAML, and one documentation page.

## Before you start

Read [Experiment config reference](config-reference.md) and inspect the built-in `arm_transit` registration in `mcore_isaac_rl/framework/registries.py`.

!!! note "Zero top-level GPU imports"
    Pass `env_factory` as a `"module.path:ClassOrFn"` string rather than importing `torch` or `isaaclab` at module import time. That keeps Linux/macOS CI (`code-units.yml`) completely GPU-free.

## Registration flow

Follow these four steps to wire a new task into the CLI, registries, and schema validator.

```mermaid
flowchart TD
    Spec[1. Define spec & exit bar] --> Reg[2. Call register_task]
    Reg --> Yaml[3. Add experiments/<task>/smoke.yaml]
    Yaml --> Test[4. Add CPU test & task doc page]
```

## Worked example: `paddle_vacuum`

### 1. Define the task spec and call `register_task`

Create `mcore_isaac_rl/rl/paddle_vacuum_spec.py` (pure NumPy, CPU-testable):

```python
from pathlib import Path
from mcore_isaac_rl import p4_spec as S
from mcore_isaac_rl.framework.registries import register_task


def paddle_vacuum_spec(gen: int, repo_root: Path | None = None) -> dict:
    """Return generation settings, exit bar, PPO defaults, and DR ranges."""
    return {
        "generation": {"gen": gen, "name": "paddle-vacuum-recovery", "dr": True},
        "exit_bar": {"success": 0.99, "collision": 0.0, "drop": 0.0},
        "eval_episodes": 1024,
        "ppo": dict(S.PPO, num_envs=1024),
        "lagrangian": {"lam": 0.5, "floor": 0.5, "kp": 5.0, "ki": 0.5, "leak": 0.05, "lam_max": 10.0, "limit": 0.0},
        "control_hz": 20.0,
    }


register_task(
    name="paddle_vacuum",
    env_id="MCorePaddleVacuum-v0",
    env_factory="mcore_isaac_rl.rl.paddle_vacuum_env:MCorePaddleVacuumEnv",
    spec=paddle_vacuum_spec,
    gates=("gpu", "native"),
    report="scripts/p4_report.py",
    description="Paddle-vacuum drop-fault and hold-time robustness recovery task.",
)
```

### 2. Add an experiment YAML

Create `isaac-rl/experiments/paddle_vacuum/smoke.yaml`:

```yaml
schema_version: 1
name: smoke
description: 64-env smoke check for paddle_vacuum recovery.
task: paddle_vacuum
generation: 2
data:
  train_stores: []
  heldout_store: fresh
training:
  iterations: 5
  chunk_size: 5
  num_envs: 64
  seed: 266
env:
  vacuum:
    mode: loss
    hold_s: 0.15
gate:
  mode: native
  episodes: 16
  allow_smoke_bar: true
```

### 3. Validate on CPU and add a doc page

1. Run `pytest tests/test_framework.py` to confirm schema validation, `get_task("paddle_vacuum")`, and `load_experiment(...)` succeed on CPU.
2. Add a short guide under `docs/simulation/framework/` and register it in `mkdocs.yml` under `extra.simulation_nav`.

Continue to [Troubleshooting](troubleshooting.md).
