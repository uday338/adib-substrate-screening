# Clones the BTP repo into Documents, builds a CUDA PyTorch environment,
# adds the Phase-1b GNN script, runs a smoke test and then the full training.
# Everything is logged to Documents\adib_gnn_setup\setup.log
$ErrorActionPreference = "Continue"
$env:PYTHONUNBUFFERED = "1"
$env:PYTHONIOENCODING = "utf-8"

$here = $PSScriptRoot
$docs = Split-Path $here -Parent
$repo = Join-Path $docs "adib-substrate-screening"
$log  = Join-Path $here "setup.log"
"" | Set-Content $log

function Log($msg) { $line = "[{0}] {1}" -f (Get-Date -Format "HH:mm:ss"), $msg; Write-Host $line -ForegroundColor Cyan; Add-Content $log $line }
function Run([scriptblock]$cmd) { & $cmd 2>&1 | ForEach-Object { $s = "$_"; Write-Host $s; Add-Content $log $s }; return $LASTEXITCODE }
function Fail($msg) { Log "FAILED: $msg"; Add-Content $log "STATUS: FAILED"; Read-Host "Press Enter to close"; exit 1 }

Log "STEP 1/6: checking GPU"
Run { nvidia-smi } | Out-Null

# ---- git + clone -----------------------------------------------------------
Log "STEP 2/6: cloning the repository into $repo"
$git = (Get-Command git -ErrorAction SilentlyContinue).Source
if (-not $git -and (Test-Path "C:\Program Files\Git\cmd\git.exe")) { $git = "C:\Program Files\Git\cmd\git.exe" }
if (-not $git) {
    Log "git not found; installing Git with winget"
    Run { winget install -e --id Git.Git --silent --accept-package-agreements --accept-source-agreements } | Out-Null
    if (Test-Path "C:\Program Files\Git\cmd\git.exe") { $git = "C:\Program Files\Git\cmd\git.exe" }
}
if (Test-Path (Join-Path $repo ".git")) {
    Log "repository already present; pulling latest"
    Run { & $git -C $repo pull } | Out-Null
} elseif ($git) {
    $rc = Run { & $git clone https://github.com/uday338/adib-substrate-screening $repo }
    if (-not (Test-Path (Join-Path $repo "run_all.py"))) { Fail "git clone did not produce the repository" }
} else {
    Log "no git available; downloading the repository as a zip instead"
    $zip = Join-Path $here "repo.zip"
    Invoke-WebRequest "https://github.com/uday338/adib-substrate-screening/archive/refs/heads/main.zip" -OutFile $zip
    Expand-Archive $zip -DestinationPath $here -Force
    Move-Item (Join-Path $here "adib-substrate-screening-main") $repo
    if (-not (Test-Path (Join-Path $repo "run_all.py"))) { Fail "zip download did not produce the repository" }
}
Copy-Item (Join-Path $here "adib_gnn.py") $repo -Force
Copy-Item (Join-Path $here "setup_and_run_gnn.ps1") $repo -Force
Log "repository ready; adib_gnn.py added"

# ---- python ----------------------------------------------------------------
Log "STEP 3/6: finding Python"
$py = $null
foreach ($cand in @("py -3.12", "py -3.13", "py -3.11", "python")) {
    $parts = $cand.Split(" ")
    $exe = $parts[0]; $rest = @($parts | Select-Object -Skip 1)
    try {
        $out = & $exe @rest -c "import sys; print(sys.executable)" 2>$null
        if ($LASTEXITCODE -eq 0 -and $out -and (Test-Path "$out")) { $py = "$out".Trim(); break }
    } catch {}
}
if (-not $py) {
    $cand = Join-Path $env:LOCALAPPDATA "Programs\Python\Python312\python.exe"
    if (-not (Test-Path $cand)) {
        Log "Python not found; installing Python 3.12 with winget"
        Run { winget install -e --id Python.Python.3.12 --silent --accept-package-agreements --accept-source-agreements } | Out-Null
    }
    if (Test-Path $cand) { $py = $cand }
}
if (-not $py) { Fail "no Python 3 found or installed" }
Log "using Python: $py"
Run { & $py --version } | Out-Null

# ---- venv + packages ------------------------------------------------------
Log "STEP 4/6: building the GPU environment (PyTorch download is ~3 GB, may take a while)"
$venv = Join-Path $repo ".venv_gnn"
if (-not (Test-Path (Join-Path $venv "Scripts\python.exe"))) { Run { & $py -m venv $venv } | Out-Null }
$vpy = Join-Path $venv "Scripts\python.exe"
if (-not (Test-Path $vpy)) { Fail "could not create the virtual environment" }
Run { & $vpy -m pip install --upgrade pip --quiet } | Out-Null
$rc = Run { & $vpy -m pip install torch --index-url https://download.pytorch.org/whl/cu128 --progress-bar off }
$rc = Run { & $vpy -m pip install numpy pandas scipy scikit-learn matplotlib pymatgen --progress-bar off }
Run { & $vpy -c "import torch; print('torch', torch.__version__, '| CUDA available:', torch.cuda.is_available(), '|', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU only')" } | Out-Null
$ok = & $vpy -c "import torch, pymatgen.core, sklearn, scipy, matplotlib; print('ok')" 2>$null
if ("$ok".Trim() -ne "ok") { Fail "package installation incomplete" }

# ---- smoke test + full run -------------------------------------------------
Set-Location $repo
Log "STEP 5/6: smoke test (2 folds per split, short training)"
$rc = Run { & $vpy -u adib_gnn.py --smoke }
if ($rc -ne 0) { Fail "smoke test crashed (exit $rc)" }
Log "smoke test passed"

Log "STEP 6/6: full training run (both GNN versions, all splits)"
$rc = Run { & $vpy -u adib_gnn.py }
if ($rc -ne 0) { Fail "full run crashed (exit $rc)" }
Log "ALL DONE. Results are in $repo\results\gnn_*.csv and $repo\figures\gnn_*.png"
Add-Content $log "STATUS: DONE"
Read-Host "Finished. Press Enter to close"
