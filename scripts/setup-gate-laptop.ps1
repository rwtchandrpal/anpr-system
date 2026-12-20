<#
.SYNOPSIS
  Set up the guard laptop for the pilot (PIL-03). Run once, in PowerShell as Administrator,
  from the repository folder.

.DESCRIPTION
  1. Registers three Windows scheduled tasks for the current user:
       Gate worker   - starts the camera worker at logon and restarts it if it stops
       Gate backup   - nightly database backup at 02:00 (scripts\backup.ps1, 7 days kept)
       Gate screen   - opens the guard screen in Edge kiosk mode at logon
  2. Stops the laptop sleeping on mains power, keeps the screen on, and syncs the clock.

  Docker Desktop must be set to "Start when you sign in" (Docker Desktop > Settings > General).
  The db and api containers restart by themselves (restart: unless-stopped).

  Every change is printed first. Run with -WhatIf to see them without changing anything.
  Remove everything again with -Uninstall.

.EXAMPLE
  scripts\setup-gate-laptop.ps1 -GuardUrl https://gate.local/guard -WhatIf
  scripts\setup-gate-laptop.ps1 -GuardUrl https://gate.local/guard
  scripts\setup-gate-laptop.ps1 -Uninstall
#>
[CmdletBinding(SupportsShouldProcess)]
param(
    [string]$GuardUrl = "https://localhost/guard",
    [string]$BackupDir = (Join-Path $HOME "gate-backups"),
    [switch]$Uninstall
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$tasks = "Gate worker", "Gate backup", "Gate screen"

if ($Uninstall) {
    foreach ($name in $tasks) {
        if ((Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) -and
            $PSCmdlet.ShouldProcess($name, "Remove scheduled task")) {
            Unregister-ScheduledTask -TaskName $name -Confirm:$false
        }
    }
    Write-Output "Scheduled tasks removed. Power settings were left as they are."
    return
}

$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
    ).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin -and -not $WhatIfPreference) { throw "Run PowerShell as Administrator." }

$worker = Join-Path $root ".venv\Scripts\gate-worker.exe"
if (-not (Test-Path $worker)) { throw "Worker not installed: $worker (see README step 7)." }
if (-not (Test-Path (Join-Path $root ".env"))) { throw "No .env in $root (copy .env.example)." }
$edge = "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe"
if (-not (Test-Path $edge)) { $edge = "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe" }

$user = "$env:USERDOMAIN\$env:USERNAME"
$logon = New-ScheduledTaskTrigger -AtLogOn -User $user
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive
# Restart a stopped worker every minute, forever; never stop it for running too long.
$keepRunning = New-ScheduledTaskSettingsSet -RestartCount 9999 -RestartInterval (New-TimeSpan -Minutes 1) `
    -ExecutionTimeLimit ([TimeSpan]::Zero) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -StartWhenAvailable -MultipleInstances IgnoreNew

$definitions = @(
    @{
        Name = "Gate worker"
        # The worker reads .env from its working folder; wait for Docker and the API first.
        Action = New-ScheduledTaskAction -Execute $worker -WorkingDirectory $root
        Trigger = $logon
        Settings = $keepRunning
    },
    @{
        Name = "Gate backup"
        Action = New-ScheduledTaskAction -Execute "pwsh.exe" -WorkingDirectory $root -Argument (
            "-NoProfile -ExecutionPolicy Bypass -File `"$root\scripts\backup.ps1`" -Dir `"$BackupDir`"")
        Trigger = New-ScheduledTaskTrigger -Daily -At "02:00"
        Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -WakeToRun -AllowStartIfOnBatteries
    },
    @{
        Name = "Gate screen"
        Action = New-ScheduledTaskAction -Execute $edge -Argument (
            "--kiosk `"$GuardUrl`" --edge-kiosk-type=fullscreen --no-first-run")
        Trigger = $logon
        Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries
    }
)
foreach ($t in $definitions) {
    if ($PSCmdlet.ShouldProcess($t.Name, "Register scheduled task")) {
        Register-ScheduledTask -TaskName $t.Name -Action $t.Action -Trigger $t.Trigger `
            -Settings $t.Settings -Principal $principal -Force | Out-Null
        Write-Output "Registered: $($t.Name)"
    }
}

if ($PSCmdlet.ShouldProcess("Power plan (mains)", "Never sleep; screen always on")) {
    powercfg /change standby-timeout-ac 0
    powercfg /change monitor-timeout-ac 0
    powercfg /change hibernate-timeout-ac 0
}
if ($PSCmdlet.ShouldProcess("Windows Time", "Resync the clock")) {
    # Entry times must be right: start the time service and sync now.
    Set-Service -Name w32time -StartupType Automatic
    Start-Service -Name w32time
    w32tm /resync /force | Out-Null
}

Write-Output @"

Done. Now:
  1. Docker Desktop > Settings > General: tick "Start when you sign in".
  2. Restart the laptop, sign in, and check: guard screen opens full screen, the camera
     banner shows online, and an Allow appears for a registered test plate.
  3. Next morning: check $BackupDir has a new gate-*.dump.
"@
