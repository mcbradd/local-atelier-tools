param([string]$Root='G:\Atelier',[string]$Library='E:\AI\models',[switch]$SkipModels)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$env:UV_CACHE_DIR="$Root\cache"
$env:UV_PYTHON_INSTALL_DIR="$Root\python"
$env:ATELIER_HOME=$Root
$env:ATELIER_LIBRARY=$Library
foreach ($dir in 'models','output','input','cache') {New-Item -ItemType Directory -Force "$Root\$dir" | Out-Null}
if(!(Test-Path -LiteralPath "$Root\ComfyUI")){git clone --branch v0.50.0 --depth=1 https://github.com/Comfy-Org/ComfyUI.git "$Root\ComfyUI"}
if((git -C "$Root\ComfyUI" rev-parse HEAD) -ne '908b255d84823bcd8449ce149bdd1ef3706a6490'){throw 'Use a fresh root or the pinned ComfyUI checkout'}
$python="$Root\env\Scripts\python.exe"
if(!(Test-Path -LiteralPath $python)){uv venv --python 3.12.13 "$Root\env"}
uv pip install --python $python torch==2.9.1 torchvision==0.24.1 torchaudio==2.9.1 --index-url https://download.pytorch.org/whl/cu130
uv pip install --python $python -r "$PSScriptRoot\requirements-win.txt"
uv pip check --python $python
if(!$SkipModels){
    & "$PSScriptRoot\models.ps1" -Root $Root -Library $Library
    if(!(Get-NetTCPConnection -LocalPort 8199 -State Listen -ErrorAction SilentlyContinue)){& "$PSScriptRoot\start.ps1" -Root $Root -Library $Library}
    & $python "$PSScriptRoot\..\atelier.py" doctor
}
