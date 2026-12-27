# O'zbekcha train holati: har 30 soniyada yangilanadi. Oynani yopsang train to'xtamaydi.
$host.UI.RawUI.WindowTitle = "Qwen3.5 o'zbekcha train - holat"
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$dir = 'E:\vl-train\uz'
while ($true) {
    $stage = 'CPT (1-bosqich, 60M token)'; $log = "$dir\train_cpt.log"
    if ((Test-Path "$dir\train_sft.log") -and (Get-Item "$dir\train_sft.log").Length -gt 0) { $stage = 'SFT (2-bosqich, savol-javob)'; $log = "$dir\train_sft.log" }
    Clear-Host
    Write-Host "=== Qwen3.5-4B o'zbekcha train ===   $(Get-Date -Format 'HH:mm:ss')" -ForegroundColor Cyan
    Write-Host "Bosqich: $stage"
    if (Test-Path $log) {
        $txt = (Get-Content $log -Raw -Encoding UTF8) -split "`r|`n"
        # tqdm's own speed is wrong after a resume (skipped steps count as instant), so measure it from the last steps of this run
        $rows = @($txt | Select-Object -Last 4000 | ForEach-Object { if ($_ -match '(\d+)/(\d+) \[([\d:]+)<[^\]]*(s/it|it/s)\]') { $e = 0; foreach ($x in $Matches[3].Split(':')) { $e = $e * 60 + [int]$x }; $m = $Matches.Clone(); $rt = if ($_ -match '([\d.]+)s/it\]') { [double]$Matches[1] } elseif ($_ -match '([\d.]+)it/s\]') { 1 / [double]$Matches[1] } else { 0 }; [pscustomobject]@{ s = [int]$m[1]; all = [int]$m[2]; e = $e; t = $m[3]; rt = $rt } } })
        if ($rows.Count -and $rows[-1].s -gt 0) {
            $cur = $rows[-1]; $done = $cur.s; $all = $cur.all; $spent = $cur.t
            $pct = [math]::Round(100 * $done / $all, 1)
            $hi = $null; $lo = $null
            for ($i = $rows.Count - 1; $i -ge 0; $i--) {
                $r = $rows[$i]
                if ($lo -and ($r.e -gt $lo.e -or $r.s -lt $lo.s - 1)) { break }
                if ($r.s -eq $done) { $hi = $r }
                $lo = $r
                if ($done - $r.s -ge 20) { break }
            }
            $sec = if ($done -gt $lo.s) { ($hi.e - $lo.e) / ($done - $lo.s) } else { 48 }
            if ($cur.rt -gt 0) { $sec = $cur.rt }  # tqdm's own speed (2026-12-28: the window math broke after a resume)
            $sec = [math]::Round([math]::Max(1, $sec), 1)
            $left = [TimeSpan]::FromSeconds(($all - $done) * $sec)
            # Checkpoints (run_train.sh: CPT --save-steps 200, SFT 300; disk keeps only the last 2: save_total_limit=2)
            $every = if ($stage -like 'SFT*') { 300 } else { 200 }
            $ckDir = if ($stage -like 'SFT*') { "$dir\out\sft\checkpoints" } else { "$dir\out\cpt\checkpoints" }
            $onDisk = @{}; Get-ChildItem $ckDir -Directory -Filter 'checkpoint-*' -ErrorAction SilentlyContinue | ForEach-Object { $onDisk[[int]($_.Name -replace '\D', '')] = $_.LastWriteTime }
            $cks = @(); for ($c = $every; $c -lt $all; $c += $every) { $cks += $c }; $cks += $all
            # Bar: 60 cells; '#' done, '.' left, '|' checkpoint (green = saved, yellow = next, gray = later)
            $W = 60
            $cells = New-Object 'string[]' $W; $col = New-Object 'string[]' $W
            for ($i = 0; $i -lt $W; $i++) { if (($i + 0.5) * $all / $W -le $done) { $cells[$i] = '#'; $col[$i] = 'Green' } else { $cells[$i] = '.'; $col[$i] = 'DarkGray' } }
            $next = ($cks | Where-Object { $_ -gt $done } | Select-Object -First 1)
            foreach ($c in $cks) { $i = [math]::Min($W - 1, [int][math]::Floor($c * $W / $all)); $cells[$i] = '|'; $col[$i] = if ($c -le $done) { 'Green' } elseif ($c -eq $next) { 'Yellow' } else { 'Gray' } }
            Write-Host ""
            Write-Host "Qadam:     $done / $all   ($pct %)" -ForegroundColor Green
            Write-Host -NoNewline "["; for ($i = 0; $i -lt $W; $i++) { Write-Host -NoNewline $cells[$i] -ForegroundColor $col[$i] }; Write-Host "]"
            Write-Host "           | = checkpoint (yashil saqlangan, sariq keyingisi, kulrang keyingilari)" -ForegroundColor DarkGray
            Write-Host ""
            Write-Host "Checkpointlar (har $every qadamda):" -ForegroundColor Cyan
            $prev = ($cks | Where-Object { $_ -le $done } | Select-Object -Last 1)
            foreach ($c in $cks) {
                $name = if ($c -eq $all) { "oxiri ($c)" } else { "checkpoint-$c" }
                if ($c -le $done) {
                    $t = if ($onDisk.ContainsKey($c)) { "diskda, " + $onDisk[$c].ToString('dd-MMM HH:mm') } else { "o'tdi (diskda yo'q, faqat oxirgi 2 tasi turadi)" }
                    Write-Host ("  [x] {0,-16} {1}" -f $name, $t) -ForegroundColor Green
                } else {
                    $eta = (Get-Date).AddSeconds(($c - $done) * $sec)
                    $mins = [int](($c - $done) * $sec / 60)
                    $hm = if ($mins -ge 60) { "{0} soat {1} daq" -f [int][math]::Floor($mins / 60), ($mins % 60) } else { "$mins daq" }
                    Write-Host ("  [ ] {0,-16} {1} qadam qoldi, ~{2}  (~{3})" -f $name, ($c - $done), $hm, $eta.ToString('dd-MMM HH:mm')) -ForegroundColor $(if ($c -eq $next) { 'Yellow' } else { 'Gray' })
                }
            }
            if ($prev) { Write-Host ("  Oxirgi checkpoint'dan beri: {0} qadam" -f ($done - $prev)) -ForegroundColor DarkGray }
            if ($stage -like 'CPT*') {
                # SFT preview (not started yet): 63318 rows / (batch 2 x accum 8), saved every 300 steps by run_train.sh
                $sftAll = [int][math]::Ceiling(63318 / 16)
                Write-Host ""
                Write-Host "SFT (2-bosqich) checkpointlari, har 300 qadamda, jami ~$sftAll qadam:" -ForegroundColor Cyan
                for ($c = 300; $c -lt $sftAll; $c += 300) { Write-Host ("  [ ] {0,-16} kutilyapti (CPT tugagach)" -f "checkpoint-$c") -ForegroundColor Gray }
                Write-Host ("  [ ] {0,-16} kutilyapti" -f "oxiri (~$sftAll)") -ForegroundColor Gray
            }
            Write-Host ""
            Write-Host "O'tdi:     $spent (oxirgi yoqilgandan beri)"
            Write-Host ("Qoldi:     ~{0} soat {1} daq" -f [int][math]::Floor($left.TotalHours), $left.Minutes) -ForegroundColor Yellow
            Write-Host "1 qadam:   $sec soniya  (~$([int](32768 / $sec)) tok/s)"
            Write-Host "Tugaydi:   ~$((Get-Date).Add($left).ToString('dd-MMM HH:mm'))"
        } else { Write-Host "`nModel yuklanyapti yoki boshlanmoqda..." }
        $l = $txt | Where-Object { $_ -match "'loss': '([\d.]+)'" } | Select-Object -Last 1
        if ($l -match "'loss': '([\d.]+)'") { Write-Host "Loss:      $($Matches[1])   (pasaysa = o'rganyapti)" }
        if ($txt | Where-Object { $_ -match 'Traceback|out of memory|CUDA error' }) { Write-Host "`n!!! XATO bor: $log" -ForegroundColor Red }
        if ($txt | Where-Object { $_ -match 'TAYYOR:' }) { Write-Host "`nBu bosqich TUGADI." -ForegroundColor Green }
    } else { Write-Host "`nLog hali yo'q." }
    $g = (nvidia-smi --query-gpu=utilization.gpu,memory.used,temperature.gpu --format=csv,noheader,nounits) -split ',\s*'
    Write-Host "`nGPU: $($g[0])% band, xotira $($g[1]) MB, $($g[2]) C"
    Write-Host "`n(Bu oynani yopsang ham train davom etadi)" -ForegroundColor DarkGray
    Start-Sleep 30
}
