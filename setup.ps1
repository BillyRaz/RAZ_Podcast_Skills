param([switch]$ASR,[switch]$InstallSkill,[string]$ExistingPython,[switch]$SmokeTest)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
if ($ExistingPython) {
 if ($ASR) { throw 'ExistingPython does not install packages. Use the default setup for -ASR.' }
 $python = (Resolve-Path -LiteralPath $ExistingPython).Path
} else {
 if (!(Test-Path .venv\Scripts\python.exe)) {
  py -3.12 -m venv .venv
  if ($LASTEXITCODE) { throw 'Install Python 3.12 with the Windows launcher' }
 }
 $python = '.\.venv\Scripts\python.exe'
}
& $python -c "import sys,struct; sys.exit(sys.version_info[:2] != (3,12) or struct.calcsize('P') != 8 or sys.prefix == sys.base_prefix)"
if ($LASTEXITCODE) { throw 'Select a Python 3.12 x64 virtual environment.' }
if (!(Test-Path 'C:\Windows\Fonts\seguibli.ttf')) { throw 'Missing Segoe UI Black Italic (seguibli.ttf).' }
if (!$ExistingPython) {
 $req = if ($ASR) {'requirements-asr.txt'} else {'requirements.txt'}
 & $python -m pip install -r $req
 if ($LASTEXITCODE) { throw 'Dependency installation failed' }
}
& $python -c "import cv2, numpy, PIL; print('OpenCV',cv2.__version__,'NumPy',numpy.__version__,'Pillow',PIL.__version__)"
if ($LASTEXITCODE) { throw 'Check the packages in requirements.txt.' }
New-Item -ItemType Directory -Force jobs,private | Out-Null
& $python app.py dry
if ($LASTEXITCODE) { throw 'Demo failed' }
if ($SmokeTest) {
 & $python smoke_test.py
 if ($LASTEXITCODE) { throw 'Offline smoke test failed' }
}
if ($InstallSkill) {
 $base = if ($env:CODEX_HOME) {$env:CODEX_HOME} else {"$HOME\.codex"}
 $dest = Join-Path $base 'skills\raz-podcast'
 if(Test-Path $dest){throw "Already installed at $dest. Preserve local edits before updating."}
 New-Item -ItemType Directory $dest | Out-Null
 Copy-Item skills\raz-podcast\SKILL.md $dest
 Set-Content -Encoding utf8 -LiteralPath "$dest\studio-root.txt" -Value $PSScriptRoot
 Write-Output "Installed in $dest. Restart Codex."
}
