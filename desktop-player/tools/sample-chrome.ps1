# Samples the headless Chrome started by tools/capture.mjs (its profile folder is named pp-capture-*):
# the GPU process's dedicated video memory, and the CPU time of all its processes.
# Usage: powershell -File sample-chrome.ps1 -Seconds 5 -Delay 5     GPL-3.0-or-later.
param([int]$Seconds = 8, [int]$Delay = 6)

function Get-Ours {
  Get-CimInstance Win32_Process -Filter "Name='chrome.exe'" | Where-Object { $_.CommandLine -like '*pp-capture-*' }
}

# Wait for the browser to come up, then for the page to settle.
$deadline = (Get-Date).AddSeconds(60)
while (-not (Get-Ours) -and (Get-Date) -lt $deadline) { Start-Sleep -Milliseconds 200 }
Start-Sleep -Seconds $Delay
$procs = Get-Ours
$gpu = $procs | Where-Object { $_.CommandLine -like '*--type=gpu-process*' } | Select-Object -First 1
$ids = $procs | ForEach-Object { $_.ProcessId }
# CPU time per process id, so a process that exits or starts mid-sample cannot make the total negative.
# Read through WMI: Get-Process cannot read the CPU time of Chrome's sandboxed processes and returns nothing for them.
function Get-Cpu($pids) {
  $h = @{}
  Get-Ours | Where-Object { $pids -contains $_.ProcessId } | ForEach-Object {
    $h[[int]$_.ProcessId] = ([double]$_.UserModeTime + [double]$_.KernelModeTime) / 1e7
  }
  $h
}
# CPU first, over a fixed window: each Get-Counter call below takes about a second by itself,
# so measuring CPU across that loop would run past the end of the page and lose every process.
$cpu0 = Get-Cpu $ids
$t0 = Get-Date
Start-Sleep -Seconds $Seconds
$cpu1 = Get-Cpu $ids
$elapsed = ((Get-Date) - $t0).TotalSeconds
$cpuDelta = 0
foreach ($k in $cpu1.Keys) { if ($cpu0.ContainsKey($k)) { $cpuDelta += $cpu1[$k] - $cpu0[$k] } }
$maxDedicated = 0
for ($i = 0; $i -lt 3; $i++) {
  if ($gpu) {
    try {
      $c = Get-Counter "\GPU Process Memory(pid_$($gpu.ProcessId)*)\Dedicated Usage" -ErrorAction Stop
      $sum = ($c.CounterSamples | Measure-Object -Property CookedValue -Sum).Sum
      if ($sum -gt $maxDedicated) { $maxDedicated = $sum }
    } catch {}
  }
}
"{0}" -f (@{
  gpuDedicatedMB = [math]::Round($maxDedicated / 1MB, 1)
  cpuPercentOfOneCore = [math]::Round(100 * $cpuDelta / $elapsed, 1)
  processes = $ids.Count
} | ConvertTo-Json -Compress)
