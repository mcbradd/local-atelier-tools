param([string]$Root="G:\Atelier",[string]$Library="E:\AI\models")
$ErrorActionPreference='Stop'
$repo=(Resolve-Path "$PSScriptRoot\..").Path
$bin="$Root\bin"
New-Item -ItemType Directory -Path $bin -Force|Out-Null
@"
@echo off
setlocal
set "ATELIER_HOME=$Root"
set "ATELIER_LIBRARY=$Library"
"$Root\env\Scripts\python.exe" "$repo\atelier.py" %*
exit /b %errorlevel%
"@|Set-Content "$bin\atelier.cmd" -Encoding ascii
$marker='<!-- local-atelier -->'
$guide=@"

$marker
## Local content creation

For media generation, VFX, 3D, recipe comparison, frame and audio review, atlas extraction and browser playback or touch checks, consider the local RTX 4090 setup first across projects. Respect the requested tool, project requirements and applicable content rules. Use the local-atelier skill or read "$repo\agents\local-atelier\SKILL.md". Run "$bin\atelier.cmd" guide for routing and examples. Run "$bin\atelier.cmd" doctor to check readiness. The server starts on demand. Keep prompts and unpublished inputs private. Review the actual result before integration and use each project's own release process.
<!-- /local-atelier -->
"@
foreach($agent in '.codex','.claude','.gemini'){
    if (!(Test-Path "$HOME\$agent")) {continue}
    $doc=switch ($agent){'.codex' {'AGENTS.md'} '.claude' {'CLAUDE.md'} '.gemini' {'GEMINI.md'}}
    $file=Join-Path "$HOME\$agent" $doc
    $target="$HOME\$agent\skills\local-atelier"
    New-Item -ItemType Directory -Force "$target\agents" |Out-Null
    (Get-Content -LiteralPath "$repo\agents\local-atelier\SKILL.md" -Raw).Replace("G:\Atelier", $Root) | Set-Content -LiteralPath "$target\SKILL.md" -Encoding utf8 -NoNewline
    Copy-Item -LiteralPath "$repo\agents\local-atelier\agents\openai.yaml" -Destination "$target\agents\openai.yaml"
    if (!(Test-Path $file) -or !(Select-String -LiteralPath $file -Pattern $marker -SimpleMatch -Quiet)) {
        Add-Content -LiteralPath $file -Value $guide -Encoding utf8
    }
    else {
        $original = Get-Content -Raw -LiteralPath $file
        $pattern = '(?s)<!-- local-atelier -->.*?<!-- /local-atelier -->'
        if ([regex]::Matches($original,$pattern).Count -ne 1) { throw "Check marker pair in $file" }
        $updated = [regex]::Replace($original,$pattern,{param($match) $guide.Trim()})
        if ($updated -cne $original) {
            Copy-Item -LiteralPath $file -Destination "$file.atelier-$([guid]::NewGuid()).bak"
            Set-Content -LiteralPath $file -Value $updated -Encoding utf8 -NoNewline
        }
    }
    Write-Host "Installed $agent skill and guide"
}
