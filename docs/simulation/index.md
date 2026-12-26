# Simulation and RL

Choose the simulator that answers your question. Start with the software twin for recipe logic. Use Isaac Sim when you need a physics scene for arm motion, and use `mcore-rl` to plan twin-proven stores, train policies, gate them natively, and export them to SW-ORC.

<div class="grid cards" markdown>

- **[Software twin](../manuals/software/simulation-setup.md)**

    Run a recipe without hardware.

- **[Isaac Sim](../manuals/software/isaac-sim-rl.md)**

    Inspect the physics scene and arm motion.

- **[RL training framework](framework/index.md)**

    Train, gate, register, and export policies with `mcore-rl`.

- **[Quick start](framework/quick-start.md)**

    Go from a fresh RBPC clone to a natively gated smoke run.

</div>

## Run a recipe without hardware

Follow [simulation setup](../manuals/software/simulation-setup.md), then [run a test vehicle](../manuals/software/run-a-recipe.md). Compare the recorded steps with the [recipe paths](../recipes/index.md).

## Investigate arm motion

Read [Isaac Sim and Isaac Lab](../manuals/software/isaac-sim-rl.md) for the scene and constraints. The [training report](../manuals/software/isaac-sim-rl-training.md) records experiment results.

## RL training framework

`mcore-rl` replaces ad-hoc workstation scripts with schema-validated experiment YAMLs, content-addressed reference stores, versioned model cards, single-twin WSL verification, and pure-NumPy SW-ORC timing export. Check the [prerequisites matrix](framework/machine-setup.md#framework-prerequisites-matrix) before choosing a workflow.

<div class="grid cards" markdown>

- **[Overview](framework/index.md)**

    Pipeline stages, registries, and ADR-0025 safety boundary.

- **[Machine setup and doctor](framework/machine-setup.md)**

    RBPC preset venvs, `mcore-rl doctor` checks, and prerequisites matrix.

- **[Config & CLI reference](framework/config-reference.md)**

    Schema-validated YAML keys and `mcore-rl` subcommands.

- **[Gates and exit bars](framework/gates.md)**

    GPU, native interval-proof, and paired TOPP-RA split gates.

- **[Models and publishing](framework/models-and-publishing.md)**

    Model cards, compact run summaries, and CI visual deduplication.

- **[Using a policy in SW-ORC](framework/sw-orc-export.md)**

    Export behind `rl-policy`, keep `classic` default, verify speed-class clamp.

</div>
