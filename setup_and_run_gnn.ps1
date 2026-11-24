# One-shot setup and run of the Phase-1b composition GNN on a Windows laptop
# with an NVIDIA GPU. Run from PowerShell inside the repository folder:
#
#   powershell -ExecutionPolicy Bypass -File setup_and_run_gnn.ps1
#
# It creates .venv_gnn (PyTorch CUDA 12.8 build + the few libraries the
# script needs), runs a 2-minute smoke test, then the full run.

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".venv_gnn")) {
    py -3.12 -m venv .venv_gnn
    if ($LASTEXITCODE -ne 0) { python -m venv .venv_gnn }
}
$py = ".\.venv_gnn\Scripts\python.exe"
& $py -m pip install --upgrade pip
& $py -m pip install torch --index-url https://download.pytorch.org/whl/cu128
& $py -m pip install numpy pandas scipy scikit-learn matplotlib pymatgen

& $py -c "import torch; print('CUDA available:', torch.cuda.is_available()); print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU only')"

& $py adib_gnn.py --smoke
& $py adib_gnn.py
