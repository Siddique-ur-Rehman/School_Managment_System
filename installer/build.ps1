# Run from the project folder
$ErrorActionPreference = "Stop"
function Check { if ($LASTEXITCODE -ne 0) { throw "Build stopped: the last step failed." } }

uv run python -m pytest; Check
uv run pyinstaller installer\SchoolManagement.spec --noconfirm --clean; Check

# Prove the packaged program can create its database, using a temporary folder
$env:SCHOOL_DATA_DIR = Join-Path $env:TEMP "school-selfcheck-$(Get-Random)"
$check = Start-Process dist\SchoolManagement\SchoolManagement.exe --self-check -Wait -PassThru
Remove-Item Env:SCHOOL_DATA_DIR
if ($check.ExitCode -ne 0) { throw "The packaged program failed its self check." }

$iscc = @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
          "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe") |
        Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw "Inno Setup 6 is not installed." }
& $iscc installer\SchoolManagement.iss; Check
Write-Host "Installer created in installer\Output"