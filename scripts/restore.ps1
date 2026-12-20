<#
.SYNOPSIS
  Restore a backup made by backup.ps1 into a database in the Docker "db" container.

.DESCRIPTION
  By default restores into a NEW database, so you can test a backup without touching the live
  one. Restoring over the live database needs -Replace: stop the API first
  (docker compose stop api), then start it again afterwards.

.EXAMPLE
  scripts\restore.ps1 -File $HOME\gate-backups\gate-20261220-020000.dump -Database gate_restore_test
  scripts\restore.ps1 -File ... -Database gate -Replace
#>
param(
    [Parameter(Mandatory)][string]$File,
    [Parameter(Mandatory)][string]$Database,
    [switch]$Replace
)
$ErrorActionPreference = "Stop"
if ($Database -notmatch '^[a-z_][a-z0-9_]*$') { throw "Database name must be lower-case letters, digits or _" }
if (-not (Test-Path $File)) { throw "No such file: $File" }
$root = Split-Path -Parent $PSScriptRoot
$compose = @("compose", "-f", (Join-Path $root "docker-compose.yml"))
$tmp = "/tmp/restore.dump"

$exists = & docker @compose exec -T db sh -c "psql -U `"`$POSTGRES_USER`" -d postgres -tAc `"SELECT 1 FROM pg_database WHERE datname = '$Database'`""
if ($exists -match "1") {
    if (-not $Replace) { throw "Database '$Database' exists. Use -Replace to overwrite it." }
    $clean = "--clean --if-exists"
} else {
    & docker @compose exec -T db sh -c "createdb -U `"`$POSTGRES_USER`" $Database"
    if ($LASTEXITCODE -ne 0) { throw "createdb failed" }
    $clean = ""
}

& docker @compose cp $File "db:$tmp"
if ($LASTEXITCODE -ne 0) { throw "Copying the backup into the container failed" }
try {
    & docker @compose exec -T db sh -c "pg_restore -U `"`$POSTGRES_USER`" -d $Database --no-owner --exit-on-error $clean $tmp"
    if ($LASTEXITCODE -ne 0) { throw "pg_restore failed (exit $LASTEXITCODE)" }
} finally {
    & docker @compose exec -T db rm -f $tmp | Out-Null
}
Write-Output "Restored $File into database '$Database'."
