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
  evaluation run holds the GPU (`p4_train`, `train_chunks`, `p4_eval`, `p4_gate`, `p4_tracking`, `camera_bridge`), then
  fails with a message. Every step runs at BelowNormal priority (WSL calls at `nice 10`), as the RBPC resource rules
  ask.
* **Preset tooling only.** The job installs nothing: no setup-python, pip, conda, Isaac Sim or Isaac Lab installs, no
  WSL provisioning. It uses the environments RBPC already has. They are set once as job variables in the workflow:
  * `PY` = `C:\venvs\mcore-isaac\Scripts\python.exe` (Isaac Sim 5.1 + Isaac Lab 2.3.2, the training environment);
  * `ORC_PY` = `C:\venvs\mcore-orc\Scripts\python.exe`;
  * `WSL_TWIN_PY` = `~/venvs/mcore-twin/bin/python` (WSL2 Ubuntu: SW-ORC and `mcore_twin_native`).

  Its first steps check that they exist and stop with a clear message if one is missing.
* **What it outputs.** One commit with the images and benchmark JSON that changed, "[MCORE-266] Update isaac-rl
  visuals [skip ci]". It is pushed back to the branch that triggered the run (`main` for a push).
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
| A generator step fails | Read the step log. A stale twin pack (`StalePackError`) is rebuilt by the Phase 3 step; Isaac Sim errors are in the step log and `%LOCALAPPDATA%\ov\pkg`. |
| C: disk low | The run summary shows C: free before and after. Check `_work` (pruned to one checkout) and `.work` folders outside the runner. |
| Leftover `python.exe` / `kit.exe` after a run | The run summary counts them. The cleanup only stops processes started from the job's checkout: stop others by hand, never a training run. |
