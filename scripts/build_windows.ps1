$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Set-Location $Root

$Python = (Get-Command python -ErrorAction Stop).Source
$Required = @('agent_tools.py', 'brain.py', 'config.yaml', 'ui/qml/Desktop.qml')
foreach ($File in $Required) {
    if (!(Test-Path $File)) { throw "Required Jarvis file missing: $File" }
}

# Use the new QML GUI entry point where available; retain buddy.py compatibility.
if (Test-Path 'jarvis_ui.py') { $Entry = 'jarvis_ui.py' }
elseif (Test-Path 'buddy.py') { $Entry = 'buddy.py' }
else { throw 'Neither jarvis_ui.py nor buddy.py exists.' }

if (!(Get-Command dumpbin -ErrorAction SilentlyContinue)) {
    throw 'dumpbin is not on PATH. The workflow must initialize MSVC with ilammy/msvc-dev-cmd.'
}

& $Python -m py_compile $Entry agent_tools.py brain.py
if ($LASTEXITCODE -ne 0) { throw 'Python syntax validation failed.' }

& $Python 'scripts/prepare_deploy_spec.py' $Entry
if ($LASTEXITCODE -ne 0) { throw 'Could not prepare pysidedeploy.spec.' }

& pyside6-deploy -c pysidedeploy.spec --force --mode standalone --keep-deployment-files --verbose
if ($LASTEXITCODE -ne 0) { throw 'pyside6-deploy failed.' }

$Exe = Get-ChildItem -Path 'dist' -Filter 'Jarvis.exe' -File -Recurse | Select-Object -First 1
if (!$Exe) {
    $Exe = Get-ChildItem -Path 'dist' -Filter '*.exe' -File -Recurse | Select-Object -First 1
}
if (!$Exe) { throw 'No executable was produced under dist/.' }

$AppDir = $Exe.Directory.FullName
$ReleaseDir = Join-Path $Root 'dist/release'
New-Item -ItemType Directory -Force -Path $ReleaseDir | Out-Null
$Zip = Join-Path $ReleaseDir 'Jarvis-Windows-x64.zip'
if (Test-Path $Zip) { Remove-Item $Zip -Force }
Compress-Archive -Path (Join-Path $AppDir '*') -DestinationPath $Zip -CompressionLevel Optimal

# Verify that the archive contains the executable.
$Listing = & tar -tf $Zip
if ($LASTEXITCODE -ne 0 -or !($Listing | Where-Object { $_ -match '\.exe$' })) {
    throw 'Windows ZIP integrity check failed or EXE is absent.'
}
Write-Host "[OK] Windows package created: $Zip"
