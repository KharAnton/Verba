param(
    [string[]] $Files = @("installer\VerbaSetup.exe", "dist\Verba.exe"),
    [string] $Output = "checksums.txt"
)

$ErrorActionPreference = "Stop"

$rows = foreach ($file in $Files) {
    if (-not (Test-Path -LiteralPath $file)) {
        Write-Warning "Skipping missing file: $file"
        continue
    }

    $hash = Get-FileHash -LiteralPath $file -Algorithm SHA256
    "SHA256  {0}  {1}" -f (Split-Path -Leaf $file), $hash.Hash.ToLowerInvariant()
}

if (-not $rows) {
    throw "No files found. Build Verba before creating checksums."
}

$rows | Set-Content -LiteralPath $Output -Encoding utf8
Write-Host "Wrote $Output"
