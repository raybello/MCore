# RBPC GitHub Actions runner (isaac-rl visuals)

Plane: [MCORE-266](https://plane.raybello.com/voltpak/browse/MCORE-266/) (SW-ORC). Owner runbook for the self-hosted
runner on the RBPC workstation. Every command below works as written in **Windows PowerShell 5.1 without admin
rights**, from a normal PowerShell window of the user `raymo`.

## 1. How it works

* **What it is.** A GitHub Actions self-hosted runner named `RBPC`, registered to `raybello/MCore`. Its labels are
  `self-hosted, Windows, X64` (added by GitHub) and `rbpc, gpu`. GitHub matches labels case-insensitively. It is
  installed in `C:\Users\raymo\actions-runner`.
* **How it starts.** The per-user scheduled task **"MCore GitHub Actions runner"** starts it at logon. It runs as
  `raymo` without admin rights, so it stops when that user logs off.
* **What runs on it.** One workflow only: `.github/workflows/isaac-rl-visuals.yml` (job `gpu`). It regenerates the
  Isaac Sim and GPU images of the isaac-rl docs. These are the Phase 1-3 renders, the live camera GIFs, the Phase 4
  rollout GIFs and the straight-line baseline. Training is never re-run: the Phase 4 visuals come from the committed
  run summaries in `isaac-rl/runs/p4/`.
* **When it runs.**
  * On a push to `main` that touches the placements, station CAD, the SW-ORC package or isaac-rl (not its `img/`).
  * By hand (`workflow_dispatch`).
  * Never on pull requests.
* **One job at a time.** The concurrency group is `rbpc-gpu`. The job waits up to 90 min while a training or
  evaluation run holds the GPU (`p4_train`, `train_chunks`, `p4_eval`, `p4_gate`, `p4_tracking`, `camera_bridge`,
  `mcore_isaac_rl.cli`, `mcore-rl`), then fails with a message. Local `mcore-rl` runs also verify the runner is idle
  (`mcore-rl doctor`) and hold `.work/rbpc_gpu.lock`. Every step runs at BelowNormal priority (WSL calls at `nice 10`),
  as the RBPC resource rules ask.
* **Preset tooling only.** The job installs nothing: no setup-python, pip, conda, Isaac Sim or Isaac Lab installs, no
  WSL provisioning. It uses the environments RBPC already has. They are set once as job variables in the workflow:
  * `PY` = `C:\venvs\mcore-isaac\Scripts\python.exe` (Isaac Sim 5.1 + Isaac Lab 2.3.2, the training environment);
  * `ORC_PY` = `C:\venvs\mcore-orc\Scripts\python.exe`;
  * `WSL_TWIN_PY` = `~/venvs/mcore-twin/bin/python` (WSL2 Ubuntu: SW-ORC and `mcore_twin_native`).

  Its first steps check that they exist and stop with a clear message if one is missing. Right after the checkout,
  "Verify the native twin and SW-ORC are built from this checkout" (`tools/rbpc_twin_check.py`) stops the job when the
  native twin in `~/venvs/mcore-twin` was not built from this commit's `twin-native` source, or when a preset
  environment holds a copy of `mcore_orc` / `mcore_isaac_rl` outside the checkout (the scripts import both from the
  checkout). A change to the twin-native build inputs (`src/`, `mcore_twin_native/`, `setup.py`, `pyproject.toml`)
  therefore fails the job until the native twin is rebuilt ([Rebuild the native twin](#rebuild-the-native-twin)).
  Changes to `twin.yaml`, the transits or the CAD do not: the native twin reads them at run time and the Phase 3 step
  rebuilds the twin pack on every run.
* **What it outputs.** One commit with the images and benchmark JSON that changed, "[MCORE-266] Update isaac-rl
  visuals [skip ci]". It is pushed back to the branch that triggered the run (`main` for a push).
  * **Only real changes are committed.** Every run rewrites all its outputs, and they never come out bit-identical:
    the benchmarks carry timestamps, commit SHAs, wall times and VRAM readings, and GPU renders and simulations vary
    slightly between runs. Before `git add`, the commit step runs `tools/visuals_dedupe.py --apply`. It restores every
    file that differs from the committed one only by that noise and prints one line per file (`COMMIT` or `skip`, with
    the reason).
  * **Benchmark JSON:** the volatile keys are ignored. Text, integers and true/false values must match exactly: input
    hashes such as `transits_geometry_hash16`, pass flags and counts. Decimal numbers must match within a small
    tolerance (plus 1e-12, `FLOAT_EPS`): one step in the last written decimal can land exactly on the tolerance in
    floating point (-0.0174 vs -0.0175 is 1.0000000000000113e-4 against 1e-4). The cam-scope registration and autofocus results in `p2b_cameras.json` get a wider tolerance per key
    (for example 0.03 um on the autofocus 3 sigma, whose limit is 1.0 um). That tolerance is now only a margin: the
    Monte Carlo itself is deterministic (next point).
  * **The cam-scope and cam-up Monte Carlo is deterministic at the source.** The sensor noise, the stage noise and the
    autofocus start positions are seeded. Each frame after a stage move renders the same in every run, but the first
    renders after a camera is attached do not. The scope white level used to come from the 2nd render and took one
    of two values, and every registration and autofocus number moved with it: run 51723581349 committed the
    autofocus 3 sigma as 0.5429 -> 0.5803 um with unchanged inputs. `verify_p2b_cameras.py --phase scope` and
    `--phase up` now render frames right after attaching the camera (`IsaacCamera.warm_up` in `camera_rig.py`),
    before they measure anything: 16 for scope, where every stage move resets the renderer's history, and 64 for up,
    where the parts are switched by visibility, which does not reset it. That was not enough for the first cam-up
    part (0402): its frame still came out one of two or three ways (run 51768475888). `--phase up` now makes one
    unmeasured pass over all parts first, and measures each part from one settled frame (`IsaacCamera.settle`),
    taking the white level from that same frame.
  * **`.md` reports:** a report follows its JSON. A change of its wording or layout is still committed.
  * **Images:** size, frame count and frame timing must match. In every frame, faint scattered pixel noise is ignored,
    but a strong local change is committed (a moved part, a changed caption).
  * **Clips whose frames never repeat:** the live camera GIFs move the scene by wall-clock time, and the lid animation
    quantises each frame to its own palette. These are compared by their time-averaged image.
  * **The camera stills are deterministic at the source, not by tolerance.** `verify_p2b_cameras.py --phase frames`
    renders each still until the frame stops changing (`IsaacCamera.settle` in `camera_rig.py`), and takes the
    cam-up exposure from that same frame. The step log prints `[frames] <camera>: settled after N renders`.
    Before, the exposure came from an earlier frame: dispatch run 51521367236 committed the SOIC-8 still at 0.6x
    brightness with unchanged inputs. A frame that does not settle within 240 renders stops the job.
  * New or deleted files are always committed.
  * **Where the tolerances come from:** three runs with the same inputs. Each tolerance is at least twice the largest
    noise measured. The exact keys and tolerances, with the measured values, are at the top of the tool.
  * A run with unchanged inputs prints "visuals unchanged" and commits nothing.
  * A failing generator still stops the job before the commit step.
* **How it cleans up after itself.** The last step always runs, even after a failure:
  * It stops the Python and Kit processes the job started from its own checkout. Training runs from the training
    worktree and is never touched.
  * It removes untracked outputs in the checkout (`.work`, `outputs/`, renders that were not committed).
  * It prunes the runner `_work` folder to this checkout.
  * It deletes runner diagnostics older than 14 days.
  * It writes "C: free before / after", the `_work` size and the number of leftover job processes into the job
    summary.

## 2. Reconfigure it

Open PowerShell and go to the install:

```powershell
Set-Location C:\Users\raymo\actions-runner
```

**Get a registration token** (needed to add or remove the runner): GitHub > `raybello/MCore` > Settings > Actions >
Runners > "New self-hosted runner" (or the runner's "..." menu > Remove). The page shows a one-hour token. Paste it
where `<TOKEN>` stands below; never commit it.

### Change the labels or the name

Stop the runner, remove its registration, register it again, then start it:

```powershell
Stop-ScheduledTask -TaskName "MCore GitHub Actions runner"
.\config.cmd remove --token <TOKEN>
.\config.cmd --url https://github.com/raybello/MCore --token <TOKEN> --name RBPC --labels rbpc,gpu --work _work --unattended
Start-ScheduledTask -TaskName "MCore GitHub Actions runner"
```

If you change the labels, change `runs-on:` in `.github/workflows/isaac-rl-visuals.yml` the same way (by PR).

### Change the triggers or the paths

Edit the `on:` block of `.github/workflows/isaac-rl-visuals.yml` in a pull request. Keep it to `push` on `main` and
`workflow_dispatch`. Never add `pull_request` or `pull_request_target`: a pull request from a fork would run its code
on this workstation.

### Move the install

```powershell
Stop-ScheduledTask -TaskName "MCore GitHub Actions runner"
.\config.cmd remove --token <TOKEN>
Set-Location C:\Users\raymo
Move-Item C:\Users\raymo\actions-runner D:\actions-runner
Set-Location D:\actions-runner
.\config.cmd --url https://github.com/raybello/MCore --token <TOKEN> --name RBPC --labels rbpc,gpu --work _work --unattended
$a = New-ScheduledTaskAction -Execute "D:\actions-runner\run.cmd" -WorkingDirectory "D:\actions-runner"
Set-ScheduledTask -TaskName "MCore GitHub Actions runner" -Action $a
Start-ScheduledTask -TaskName "MCore GitHub Actions runner"
```

Then change `RUNNER_HOME` in the workflow `env:` (by PR), so the cleanup finds `_diag`.

### Update the runner version

The runner updates itself when GitHub releases a new version (it downloads it, restarts and logs it in `_diag`). To
update by hand: stop it, unpack the new `actions-runner-win-x64-<version>.zip` from
<https://github.com/actions/runner/releases> over the install, and start it again. Updating keeps the registration.

```powershell
Stop-ScheduledTask -TaskName "MCore GitHub Actions runner"
Expand-Archive -Path $HOME\Downloads\actions-runner-win-x64-<version>.zip -DestinationPath C:\Users\raymo\actions-runner -Force
Start-ScheduledTask -TaskName "MCore GitHub Actions runner"
```

### Rebuild the native twin

Needed when the job stops at "Verify the native twin and SW-ORC are built from this checkout" (the message says
"not built from this checkout"), that is after a merge that changed `platform/software/units/orchestrator/04-build/src/twin-native`
outside `bench/` and `tests/`. Wait until no job is running (Settings > Actions > Runners: `RBPC` idle). From a
PowerShell window in a clean checkout of `main` on RBPC (its root folder):

```powershell
$src = wsl -e wslpath -a "$PWD\platform\software\units\orchestrator\04-build\src\twin-native"
$root = wsl -e wslpath -a "$PWD"
wsl -e bash -lc "cd ~ && ~/venvs/mcore-twin/bin/python -m pip freeze > ~/build/freeze_before.txt && rsync -a --delete --exclude build --exclude '*.egg-info' --exclude __pycache__ --exclude .pytest_cache $src/ ~/build/twin-native/ && cd ~/build/twin-native && nice -n 10 ~/venvs/mcore-twin/bin/python -m pip install -q --no-deps --no-build-isolation --force-reinstall . && ~/venvs/mcore-twin/bin/python -m pip freeze | diff ~/build/freeze_before.txt - && echo 'pip freeze unchanged: only mcore_twin_native was rebuilt'"
wsl -e bash -lc "cd ~ && ~/venvs/mcore-twin/bin/python $root/tools/rbpc_twin_check.py native --stamp && ~/venvs/mcore-twin/bin/python $root/tools/rbpc_twin_check.py native"
```

* The first line copies the source to `~/build/twin-native` (the build folder the venv was installed from) and
  rebuilds only `mcore_twin_native` (`--no-deps`, with the venv's own pybind11, Coal and Eigen: `--no-build-isolation`,
  nothing downloaded). It takes about 45 s and prints "pip freeze unchanged". A `diff` output instead means another
  package changed: stop and report it.
* The second line records the source hash in the installed package (`SOURCE_SHA256`) and checks it. It refuses to
  stamp an install whose Python files differ from the source. A reinstall without `--stamp` fails the job's check.
* Then run the workflow again (Actions > isaac-rl-visuals > Run workflow).

### Stop, start or disable it

```powershell
Get-ScheduledTask -TaskName "MCore GitHub Actions runner" | Select-Object TaskName, State
Stop-ScheduledTask   -TaskName "MCore GitHub Actions runner"     # stop now (it starts again at the next logon)
Start-ScheduledTask  -TaskName "MCore GitHub Actions runner"     # start now
Disable-ScheduledTask -TaskName "MCore GitHub Actions runner"    # no start at logon until enabled again
Enable-ScheduledTask  -TaskName "MCore GitHub Actions runner"
Get-Process Runner.Listener -ErrorAction SilentlyContinue        # is it running?
```

A stopped runner shows "Offline" in Settings > Actions > Runners. Jobs then wait in the queue until it is back.

### Read its logs

* Each job's log is in GitHub: the Actions tab > the run > job `gpu`. The cleanup table is at the bottom of the run
  summary.
* The runner's own logs are in `C:\Users\raymo\actions-runner\_diag`: `Runner_*.log` (connection, updates) and
  `Worker_*.log` (one per job). The job keeps the last 14 days.

```powershell
Get-ChildItem C:\Users\raymo\actions-runner\_diag | Sort-Object LastWriteTime -Descending | Select-Object -First 5
Get-Content (Get-ChildItem C:\Users\raymo\actions-runner\_diag\Runner_*.log | Sort-Object LastWriteTime | Select-Object -Last 1).FullName -Tail 50
```

### Remove it completely

```powershell
Stop-ScheduledTask -TaskName "MCore GitHub Actions runner"
Set-Location C:\Users\raymo\actions-runner
.\config.cmd remove --token <TOKEN>
Unregister-ScheduledTask -TaskName "MCore GitHub Actions runner" -Confirm:$false
Set-Location C:\Users\raymo
Remove-Item C:\Users\raymo\actions-runner -Recurse -Force
```

Then remove or disable the workflow (`.github/workflows/isaac-rl-visuals.yml`) by PR, so pushes to `main` do not
queue jobs that never start.

## 3. Security

* **The repository is public.** Anyone can open a pull request, and a self-hosted runner runs whatever code a workflow
  gives it, with the rights of `raymo` on this workstation.
* **No pull request triggers.** `isaac-rl-visuals.yml` runs only on `push` to `main` and `workflow_dispatch`. Both need
  write access to the repository. Do not add `pull_request` or `pull_request_target` to any workflow that targets
  `[self-hosted, …, rbpc]`.
* **Fork pull request approval.** GitHub > Settings > Actions > General > "Fork pull request workflows from outside
  collaborators": keep **"Require approval for all outside collaborators"**. Workflows from forks then wait for an
  approval even on the hosted runners.
* **No admin rights and no secrets.** The runner has no admin rights. The job uses only the built-in `GITHUB_TOKEN`
  (permission `contents: write`, to commit the images). Keep tokens and keys out of the runner folder and of the
  workflow.
* **Only this repository.** The runner is registered to `raybello/MCore` alone.
* **Log privacy.** This repository is public, so runner job logs are visible to anyone. Workflows must never print
  the full `nvidia-smi` output (which lists every process using the GPU, including desktop apps), process name
  tables, or other personal data. Use `nvidia-smi --query-gpu=name,driver_version,...` to print GPU numbers only.
  The smoke job (`rbpc-smoke.yml`) and visuals job (`isaac-rl-visuals.yml`) follow this rule; a CI lint step
  (`check_rbpc_smi`) fails any PR that introduces a bare `nvidia-smi` call without `--query-gpu` on an rbpc runner.

## 4. Troubleshooting

| symptom | cause and fix |
|---|---|
| Runner "Offline" in Settings > Actions > Runners | `raymo` logged off, or the task is stopped or disabled: log in, `Start-ScheduledTask -TaskName "MCore GitHub Actions runner"`; check `_diag\Runner_*.log`. |
| Job "Queued", never starts | Runner offline, or `runs-on` labels do not match the runner's (Settings > Actions > Runners shows them), or another `rbpc-gpu` job is running. |
| Fails at "Verify the preset environments" | A venv or WSL is missing or moved: the message names it. Restore it (isaac-rl README "Reproducing the RBPC Environment"; WSL `~/venvs/mcore-twin`) or change the path in the workflow `env:`; the workflow never installs it. |
| Fails at "Wait until no training run holds the GPU" after 90 min | A training run was on. Run the workflow again when it is done (Actions > isaac-rl-visuals > Run workflow). |
| Fails at "Verify the native twin and SW-ORC are built from this checkout" | "not built from this checkout": the twin-native source changed since the last rebuild. [Rebuild the native twin](#rebuild-the-native-twin), then run the workflow again. "SW-ORC copy in the preset environment": a venv holds `mcore_orc` or `mcore_isaac_rl` outside the checkout; uninstall it there (ask the owner first). |
| Phase 3 stops after `verify_p3_clearance.py` (exit 1) | The GPU evaluator missed a native-twin violation (false negatives > 0) or a rule or pair differs. `benchmarks/p3_clearance_parity.json` in the step's checkout lists `fn_cases`. First check the native twin is current (the step before); otherwise it is an evaluator bug for SW-ORC, never a reason to skip the gate. |
| A generator step fails | Read the step log. A stale twin pack (`StalePackError`) is rebuilt by the Phase 3 step; Isaac Sim errors are in the step log and `%LOCALAPPDATA%\ov\pkg`. |
| A real change was not committed (`skip` in the commit step log) | The change is within the noise tolerance of `tools/visuals_dedupe.py`. Check the logged reason. If a field is wrongly listed as volatile or a tolerance is too loose, fix it in the tool (with a test in `tools/tests/test_visuals_dedupe.py`) by PR. |
| Every run still commits the same file | The file has noise the tool does not know about. The `COMMIT` line names the first differing field or the pixel statistics. Add the field to `VOLATILE_KEYS` only if it is a wall time, hardware reading or bookkeeping value, never a result. A Monte-Carlo result gets a `KEY_TOL` entry and an animation gets an `IMG_TIME_MEAN` entry, each set from measured run-to-run spread. Fix a render that is not deterministic at its source first: a still gets its exposure and its image from one settled frame (`IsaacCamera.settle`). |
| C: disk low | The run summary shows C: free before and after. Check `_work` (pruned to one checkout) and `.work` folders outside the runner. |
| Leftover `python.exe` / `kit.exe` after a run | The run summary counts them. The cleanup only stops processes started from the job's checkout: stop others by hand, never a training run. |
