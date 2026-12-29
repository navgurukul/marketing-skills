# Brings this computer's ads-and-copy plugin up to the newest version.
# Claude's own auto-update is off in sessions started by the desktop app, so Windows runs this daily.
#   .\scripts\update-laptop.ps1 -Install    set up the daily task (07:00, or when the computer next wakes)
#   .\scripts\update-laptop.ps1             update now
param([switch]$Install)
$log = Join-Path $HOME '.claude\marketing-skills-update.log'
if ($Install) {
    $run = "--headless powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`""
    $action = New-ScheduledTaskAction -Execute 'conhost.exe' -Argument $run
    $trigger = New-ScheduledTaskTrigger -Daily -At '07:00'
    $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 10)
    Register-ScheduledTask -TaskName 'NavGurukul marketing skills update' -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null
    return
}
$claude = Join-Path $HOME '.local\bin\claude.exe'
if (-not (Test-Path $claude)) { $claude = 'claude' }
$env:GIT_TERMINAL_PROMPT = '0'
$out = @(& $claude plugin marketplace update navgurukul-marketing) + @(& $claude plugin update 'ads-and-copy@navgurukul-marketing')
$code = $LASTEXITCODE
$lines = @("== $(Get-Date -Format 'yyyy-MM-dd HH:mm') exit $code") + $out
if (Test-Path $log) { $lines = @(Get-Content $log -Tail 200) + $lines }
$lines | Out-File $log -Encoding utf8
exit $code
