param([switch]$ASR,[switch]$InstallSkill)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
if (!(Test-Path .venv\Scripts\python.exe)) {
 py -3.12 -m venv .venv
 if ($LASTEXITCODE) { throw 'Install Python 3.12 with the Windows launcher' }
}
$python = '.\.venv\Scripts\python.exe'
$req = if ($ASR) {'requirements-asr.txt'} else {'requirements.txt'}
& $python -m pip install -r $req
if ($LASTEXITCODE) { throw 'Dependency installation failed' }
New-Item -ItemType Directory -Force jobs,private | Out-Null
& $python app.py dry
if ($LASTEXITCODE) { throw 'Demo failed' }
if ($InstallSkill) {
 $base = if ($env:CODEX_HOME) {$env:CODEX_HOME} else {"$HOME\.codex"}
 $dest = Join-Path $base 'skills\raz-podcast'
 if(Test-Path $dest){throw "Already installed at $dest. Preserve local edits before updating."}
 New-Item -ItemType Directory $dest | Out-Null
 Copy-Item skills\raz-podcast\SKILL.md $dest
 Set-Content -Encoding utf8 -LiteralPath "$dest\studio-root.txt" -Value $PSScriptRoot
 Write-Output "Installed in $dest. Restart Codex."
}
