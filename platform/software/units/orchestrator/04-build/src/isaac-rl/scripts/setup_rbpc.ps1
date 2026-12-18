<#
.SYNOPSIS
    Idempotent native Windows 11 provisioning script for MCore Isaac Sim 5.1.0 + Isaac Lab v2.3.2 on RBPC.

.DESCRIPTION
    Plane: [MCORE-262](https://plane.raybello.com/voltpak/browse/MCORE-262/) (SW-ORC)
    ADR:   00-program/decisions/ADR-0025-isaac-sim-rl-arm-motion.md

    Installs Python 3.11, creates C:\venvs\mcore-isaac (outside the git worktree),
    installs NVIDIA Isaac Sim 5.1.0 + PyTorch 2.7.0+cu128 (Blackwell sm_120),
    clones Isaac Lab v2.3.2 to C:\isaac-lab, installs all Isaac Lab extensions + rsl_rl,
    verifies CUDA on GPU 0 (NVIDIA GeForce RTX 5070 Ti), and runs Isaac Sim's official
    headless compatibility check.

    Native Windows 11 ONLY (not WSL2).
#>

[CmdletBinding()]
param(
    [string]$VenvPath = "C:\venvs\mcore-isaac",
    [string]$IsaacLabPath = "C:\isaac-lab",
    [string]$IsaacLabTag = "v2.3.2",
    [string]$IsaacSimVersion = "5.1.0",
    [switch]$SkipCompatibilityCheck
)

$ErrorActionPreference = "Stop"

# Pin GPU 0 (NVIDIA GeForce RTX 5070 Ti; avoids secondary GTX 1080 in Device Manager Code 31)
$env:CUDA_VISIBLE_DEVICES = "0"
$env:OMNI_KIT_ACCEPT_EULA = "YES"

Write-Host "=== [1/7] Checking host prerequisites (native Windows 11, disk, LongPaths, GPU 0) ==="
if ($env:WSL_DISTRO_NAME) {
    throw "WSL2 detected ($env:WSL_DISTRO_NAME). Isaac Sim must be installed natively on Windows 11."
}

$drive = Get-PSDrive C
$freeGb = [math]::Round($drive.Free / 1GB, 2)
Write-Host "C: free space: $freeGb GB"
if ($freeGb -lt 25) {
    throw "Insufficient free space on C: ($freeGb GB < 25 GB minimum)."
}

$longPaths = (Get-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem" -Name "LongPathsEnabled" -ErrorAction SilentlyContinue).LongPathsEnabled
if ($longPaths -ne 1) {
    Write-Warning "LongPathsEnabled is not 1. Run as Administrator: New-ItemProperty -Path 'HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem' -Name 'LongPathsEnabled' -Value 1 -PropertyType DWORD -Force"
} else {
    Write-Host "LongPathsEnabled = 1 (OK)"
}

$gpu0 = (& nvidia-smi --id=0 --query-gpu=name,driver_version,memory.total --format=csv,noheader).Trim()
Write-Host "GPU 0: $gpu0"
if ($gpu0 -notmatch "RTX 5070 Ti") {
    Write-Warning "GPU 0 is '$gpu0' (expected NVIDIA GeForce RTX 5070 Ti on RBPC)."
}

Write-Host "=== [2/7] Ensuring Python 3.11 and virtual environment at $VenvPath ==="
$py311 = $null
try {
    $py311 = (& py -3.11 -c "import sys; print(sys.executable)" 2>$null).Trim()
} catch {}

if (-not $py311 -or -not (Test-Path $py311)) {
    Write-Host "Installing Python 3.11 via winget..."
    & winget install --id Python.Python.3.11 -e --silent --accept-package-agreements --accept-source-agreements
    $py311 = (& py -3.11 -c "import sys; print(sys.executable)").Trim()
}
Write-Host "Python 3.11 executable: $py311"

$venvParent = Split-Path -Parent $VenvPath
New-Item -ItemType Directory -Force -Path $venvParent | Out-Null
$py = Join-Path $VenvPath "Scripts\python.exe"
if (-not (Test-Path $py)) {
    & $py311 -m venv $VenvPath
}
& $py --version

Write-Host "=== [3/7] Pinning build tooling (setuptools<81 for flatdict) ==="
& $py -m pip install --no-cache-dir --upgrade pip
& $py -m pip install --no-cache-dir "setuptools<81" wheel

Write-Host "=== [4/7] Installing NVIDIA Isaac Sim $IsaacSimVersion ==="
$hasIsaac = $false
try {
    $ver = (& $py -c "import importlib.metadata as m; print(m.version('isaacsim'))" 2>$null).Trim()
    if ($ver -like "$IsaacSimVersion*") { $hasIsaac = $true }
} catch {}

if (-not $hasIsaac) {
    & $py -m pip install --no-cache-dir "isaacsim[all,extscache]==$IsaacSimVersion" --extra-index-url https://pypi.nvidia.com
} else {
    Write-Host "isaacsim $ver already installed."
}

Write-Host "=== [5/7] Cloning and installing Isaac Lab $IsaacLabTag at $IsaacLabPath ==="
if (-not (Test-Path $IsaacLabPath)) {
    & git clone --branch $IsaacLabTag --depth 1 https://github.com/isaac-sim/IsaacLab.git $IsaacLabPath
} else {
    Write-Host "Isaac Lab already present at $IsaacLabPath"
}

& $py -m pip install --no-cache-dir --no-build-isolation "flatdict==4.0.1"

$extensions = @(
    (Join-Path $IsaacLabPath "source\isaaclab"),
    (Join-Path $IsaacLabPath "source\isaaclab_assets"),
    (Join-Path $IsaacLabPath "source\isaaclab_contrib"),
    (Join-Path $IsaacLabPath "source\isaaclab_mimic"),
    ((Join-Path $IsaacLabPath "source\isaaclab_rl") + "[rsl_rl]"),
    (Join-Path $IsaacLabPath "source\isaaclab_tasks")
)
foreach ($ext in $extensions) {
    Write-Host "Installing editable: $ext"
    & $py -m pip install --no-cache-dir --no-build-isolation -e $ext
}

Write-Host "=== [6/7] Enforcing PyTorch 2.7.0+cu128 (Blackwell sm_120) and compatible pins ==="
& $py -m pip install --no-cache-dir "packaging==23.0" "tensordict==0.8.3" --no-deps
& $py -m pip install --no-cache-dir --force-reinstall --no-deps `
    "torch==2.7.0" "torchvision==0.22.0" "torchaudio==2.7.0" `
    --index-url https://download.pytorch.org/whl/cu128

& $py -c "import torch, tensordict, rsl_rl, importlib.metadata as m; assert torch.cuda.is_available(); print('torch:', torch.__version__, 'cuda:', torch.version.cuda, 'dev0:', torch.cuda.get_device_name(0), 'cap:', torch.cuda.get_device_capability(0), 'isaacsim:', m.version('isaacsim'), 'isaaclab:', m.version('isaaclab'), 'rsl-rl-lib:', m.version('rsl-rl-lib'))"

if (-not $SkipCompatibilityCheck) {
    Write-Host "=== [7/7] Running official Isaac Sim compatibility_check (headless) ==="
    $isaacExe = Join-Path $VenvPath "Scripts\isaacsim.exe"
    & $isaacExe isaacsim.exp.compatibility_check --no-window --/app/quitAfter=5
}

Write-Host "=== RBPC Isaac Sim / Isaac Lab provisioning complete ==="
