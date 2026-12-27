# Stops the train once checkpoint-<Step> is fully saved (user 2026-12-24: "keyingi checkpointgacha qilsin").
# Run hidden: powershell -File stop-at.ps1 -Step 600 [-Stage cpt|sft]. Log: stop-at.log
param([Parameter(Mandatory)][int]$Step, [string]$Stage = 'cpt')
$dir = 'E:\vl-train\uz'; $ck = "$dir\out\$Stage\checkpoints\checkpoint-$Step"; $log = "$dir\stop-at.log"
function Note($s) { Add-Content $log "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $s" }
Note "waiting for checkpoint-$Step ($Stage)"
while (-not (Test-Path "$ck\trainer_state.json")) {
    Start-Sleep 30
    if (-not (Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'train_uz' })) { Note 'train process is gone before the checkpoint: nothing to stop'; exit }
}
$s1 = -1; do { $s0 = $s1; Start-Sleep 30; $s1 = (Get-ChildItem $ck -Recurse -File | Measure-Object Length -Sum).Sum } while ($s1 -ne $s0)
Note "checkpoint-$Step saved ($([math]::Round($s1 / 1MB)) MB), stopping"
$p = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'run_train|train_uz' }
$p | Sort-Object { if ($_.Name -eq 'bash.exe') { 0 } else { 1 } } | ForEach-Object { taskkill /PID $_.ProcessId /T /F 2>&1 | Out-Null }
Start-Sleep 5
Note ("stopped; left: " + @(Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'run_train|train_uz' }).Count)
