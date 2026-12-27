# Resumes the train from its last checkpoint and lets stop-at.ps1 end it once checkpoint-<Step> is saved (user 2026-12-27).
# First waits (at most -MaxWaitMin) until no game bot / Unity uses the GPU: a train that starts with little free VRAM stays slow.
# Run hidden: powershell -File start-to.ps1 -Step 2400 [-Stage cpt|sft]. Log: stop-at.log
param([Parameter(Mandatory)][int]$Step, [string]$Stage = 'sft', [int]$MaxWaitMin = 12)
$dir = 'E:\vl-train\uz'; $log = "$dir\stop-at.log"
function Write-Note($s) { Add-Content $log "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $s" }
function Test-Train { [bool](Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match 'train_uz\.py' }) }
if (Test-Train) { Write-Note 'start-to: the train runs already' }
else {
    $end = (Get-Date).AddMinutes($MaxWaitMin); $free = 0
    while ((Get-Date) -lt $end -and $free -lt 5) {
        if (Get-Process Unity, WobbleManor, Gallery -ErrorAction SilentlyContinue) { $free = 0 } else { $free++ }
        Start-Sleep 5
    }
    $si = New-CimInstance -ClassName Win32_ProcessStartup -ClientOnly -Property @{ ShowWindow = [uint16]0 }
    $r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = '"C:\Program Files\Git\bin\bash.exe" run_train.sh resume'; CurrentDirectory = $dir; ProcessStartupInformation = $si }
    Write-Note "start-to: train started (pid $($r.ProcessId), result $($r.ReturnValue)), goal checkpoint-$Step"
    for ($i = 0; $i -lt 24 -and -not (Test-Train); $i++) { Start-Sleep 5 }
    if (-not (Test-Train)) { Write-Note 'start-to: train_uz.py did not appear, see train_sft.log'; exit 1 }
}
& "$dir\stop-at.ps1" -Step $Step -Stage $Stage
