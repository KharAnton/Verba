# Build an unsigned MSIX. No Store submission, signing, or publishing is performed.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$IdentityName,
    [Parameter(Mandatory=$true)][string]$Publisher,
    [Parameter(Mandatory=$true)][string]$PublisherDisplayName,
    [string]$DisplayName = 'Verba',
    [string]$SourceUrl,
    [switch]$Preview,
    [string]$OutputDirectory = 'dist-store'
)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)

if (-not [Environment]::Is64BitProcess) { throw 'Use an x64 Python and PowerShell.' }
$pythonArch = python -c "import platform; print(platform.machine())"
if ($LASTEXITCODE -ne 0 -or $pythonArch -ne 'AMD64') { throw 'An x64 Python installation is required.' }
$kits = Join-Path ${env:ProgramFiles(x86)} 'Windows Kits\10\bin'
$makeAppx = Get-ChildItem $kits -Recurse -Filter MakeAppx.exe -File |
    Where-Object { $_.Directory.Name -eq 'x64' } |
    Sort-Object { try { [version]$_.Directory.Parent.Name } catch { [version]'0.0' } } -Descending |
    Select-Object -First 1
if (-not $makeAppx) { throw 'Install Windows SDK (MSIX Packaging Tools).' }

$revision = git rev-parse HEAD
if ($LASTEXITCODE -ne 0) { throw 'Build from a committed Git checkout.' }
if (git status --porcelain --untracked-files=no) { throw 'Commit tracked changes before building.' }
if ($Preview) {
    if (-not $SourceUrl) { $SourceUrl = "https://github.com/KharAnton/Verba/tree/$revision" }
} elseif (-not $SourceUrl) {
    throw 'Provide the publicly hosted complete corresponding-source URL or use -Preview.'
}
$out = [IO.Path]::GetFullPath($OutputDirectory)
if (Test-Path $out) { throw "Output directory already exists: $out. Choose a new directory." }
New-Item -ItemType Directory -Path $out | Out-Null
$dist = Join-Path $out 'frozen'
$work = Join-Path $out 'build'
$stage = Join-Path $out 'package'
$root = (Get-Location).Path
$icon = Join-Path $root 'verba.ico'
$logo = Join-Path $root 'verba.png'
$hook = Join-Path $root 'scripts\store_runtime_hook.py'
$entry = Join-Path $root 'verba.pyw'
python -m PyInstaller --noconfirm --clean --onedir --windowed --noupx --name Verba `
    --distpath $dist --workpath $work --specpath $out `
    --icon $icon --add-data "${logo};." --collect-all keyring `
    --exclude-module keyboard --runtime-hook $hook $entry
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed.' }

$previewArgs = @()
if ($Preview) { $previewArgs = @('--preview') }
python scripts/prepare_store_package.py --frozen (Join-Path $dist 'Verba') --stage $stage `
    --name $IdentityName --publisher $Publisher --publisher-display-name $PublisherDisplayName `
    --display-name $DisplayName --source-url $SourceUrl --revision $revision @previewArgs
if ($LASTEXITCODE -ne 0) { throw 'Staging failed.' }
$version = python -c "import tomllib; print(tomllib.load(open('pyproject.toml','rb'))['project']['version'])"
if ($LASTEXITCODE -ne 0) { throw 'Could not read app version.' }
$suffix = if ($Preview) { '-LOCAL-PREVIEW' } else { '' }
$msix = Join-Path $out "Verba-$version-x64$suffix.msix"
& $makeAppx.FullName pack /d $stage /p $msix /o
if ($LASTEXITCODE -ne 0) { throw 'MakeAppx failed.' }

# Verify package contents can be unpacked by the Windows SDK.
$verify = Join-Path $out 'verify'
& $makeAppx.FullName unpack /p $msix /d $verify /o
if ($LASTEXITCODE -ne 0) { throw 'MakeAppx validation failed.' }
if (-not (Test-Path (Join-Path $verify 'Verba.exe'))) { throw 'Package missing Verba.exe.' }
$archive = Join-Path $out "Verba-$version-project-source.zip"
git archive --format=zip "--output=$archive" HEAD
if ($LASTEXITCODE -ne 0) { throw "Project source archive failed." }
Copy-Item (Join-Path $stage "ThirdPartyNotices\dependencies.txt") (Join-Path $out "dependencies.txt")
Get-FileHash $msix -Algorithm SHA256 | Format-List
Write-Host "Unsigned MSIX: $msix"
