param([string]$Root="G:\Atelier",[string]$Library="E:\AI\models",[string[]]$Only=@())
$ErrorActionPreference="Stop"
foreach ($item in (Get-Content "$PSScriptRoot/models.json" -Raw | ConvertFrom-Json)) {
    if ($Only -and $item.id -notin $Only) {continue}
    if ($item.library -and !(Test-Path -LiteralPath "$Root/models/$($item.path)")) {
        $shared=Join-Path $Library $item.library
        if ((Test-Path -LiteralPath $shared) -and (Get-FileHash -LiteralPath $shared).Hash -eq $item.sha256) {
            Write-Host "Verified shared $($item.id)"
            continue
        }
    }
    $dest=Join-Path "$Root/models" $item.path
    New-Item -ItemType Directory -Path (Split-Path $dest) -Force | Out-Null
    if (!(Test-Path -LiteralPath $dest)) {
        Write-Host "Downloading $($item.id)"
        curl.exe -fsSL --speed-limit 1800000 --speed-time 35 --retry-all-errors --retry 6 --retry-delay 5 -C - --output "$dest.partial" $item.url
        if($LASTEXITCODE){throw "Transfer failed for $dest"}
        if ((Get-FileHash -LiteralPath "$dest.partial").Hash -ne $item.sha256) {throw "Checksum mismatch for $dest"}
        Move-Item -LiteralPath "$dest.partial" -Destination $dest
    } elseif ((Get-FileHash -LiteralPath $dest).Hash -ne $item.sha256) {throw "Unexpected existing file $dest"}
    Write-Host "Verified $($item.id)"
}
