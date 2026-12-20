<#
.SYNOPSIS
  Back up the gate database (PIL-04). Keeps the newest backups for -KeepDays days.

.DESCRIPTION
  Runs pg_dump inside the Docker "db" container (custom format, compressed) and copies the
  file out. Backups hold personal data (plates, times), so they go to a folder outside the
  repository. Plate images are not backed up: they are deleted by retention anyway.

.EXAMPLE
  scripts\backup.ps1
  scripts\backup.ps1 -Dir D:\gate-backups -KeepDays 7
#>
param(
    [string]$Dir = (Join-Path $HOME "gate-backups"),
    [int]$KeepDays = 7
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$compose = @("compose", "-f", (Join-Path $root "docker-compose.yml"))

New-Item -ItemType Directory -Force -Path $Dir | Out-Null
$name = "gate-{0}.dump" -f (Get-Date -Format "yyyyMMdd-HHmmss")
$file = Join-Path $Dir $name
$tmp = "/tmp/$name"

& docker @compose exec -T db sh -c "pg_dump -U `"`$POSTGRES_USER`" -d `"`$POSTGRES_DB`" -Fc -f $tmp"
if ($LASTEXITCODE -ne 0) { throw "pg_dump failed (exit $LASTEXITCODE)" }
try {
    & docker @compose cp "db:$tmp" $file
    if ($LASTEXITCODE -ne 0) { throw "Copying the backup out of the container failed" }
} finally {
    & docker @compose exec -T db rm -f $tmp | Out-Null
}
if ((Get-Item $file).Length -lt 1024) { throw "Backup $file is suspiciously small" }

$cutoff = (Get-Date).AddDays(-$KeepDays)
Get-ChildItem -Path $Dir -Filter "gate-*.dump" |
    Where-Object { $_.LastWriteTime -lt $cutoff } |
    Remove-Item -Confirm:$false

Write-Output "Backup written: $file ($([math]::Round((Get-Item $file).Length / 1KB)) KB)"
