# Timing of the installed app on the CI runner, taken inside a build run so the
# numbers belong to that build. Cold start is measured with the app's user config
# and the Mesa shader cache moved aside first, and the report says what moved.
param(
  [string]$AppRoot = 'C:/DeltaTest',
  [string]$OutDir = 'dist/v21h7/perf',
  [int]$Runs = 3
)
$ErrorActionPreference = 'Continue'
New-Item -ItemType Directory -Force $OutDir | Out-Null
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$report = [ordered]@{ started = (Get-Date).ToString('s'); runs_per_workload = $Runs; cleared = @(); workloads = [ordered]@{} }

$c = Get-CimInstance Win32_Processor | Select-Object -First 1
$m = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB, 1)
$o = Get-CimInstance Win32_OperatingSystem
$g = Get-CimInstance Win32_VideoController | Select-Object -First 1
$report.hardware = [ordered]@{
  cpu = $c.Name.Trim(); cores = $c.NumberOfCores; threads = $c.NumberOfLogicalProcessors
  ram_gb = $m; os = "$($o.Caption) $($o.Version)"; gpu = $g.Name; gpu_driver = $g.DriverVersion
  note = 'Windows Server 2022 CI runner with Mesa llvmpipe software OpenGL, not real hardware'
}

$cmd = Get-ChildItem $AppRoot -Recurse -Filter FreeCADCmd.exe -ErrorAction SilentlyContinue | Select-Object -First 1
$gui = Get-ChildItem $AppRoot -Recurse -Filter FreeCAD.exe -ErrorAction SilentlyContinue | Where-Object { $_.Directory.Name -eq 'bin' } | Select-Object -First 1
$report.freecadcmd = if ($cmd) { $cmd.FullName } else { 'missing' }
$report.freecad_gui = if ($gui) { $gui.FullName } else { 'missing' }

function Clear-State([string]$why) {
  Get-Process -Name FreeCAD, FreeCADCmd -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
  Start-Sleep 2
  $cfg = Join-Path $env:APPDATA 'FreeCAD'
  if (Test-Path $cfg) {
    $to = "$cfg.moved-$stamp-$($script:moveCount)"
    Move-Item $cfg $to -Force -ErrorAction SilentlyContinue
    $script:moveCount++
    $report.cleared += "user config $cfg -> $to ($why)"
  }
  foreach ($p in @((Join-Path $env:TEMP 'mesa_shader_cache'), (Join-Path $env:LOCALAPPDATA 'mesa_shader_cache'))) {
    if (Test-Path $p) {
      Move-Item $p "$p.moved-$stamp-$($script:moveCount)" -Force -ErrorAction SilentlyContinue
      $script:moveCount++
      $report.cleared += "mesa shader cache $p moved aside ($why)"
    }
  }
}
$script:moveCount = 0

function Stats($values) {
  $sorted = $values | Sort-Object
  $n = $sorted.Count
  $median = if ($n % 2) { $sorted[[int](($n - 1) / 2)] } else { [math]::Round((($sorted[$n / 2 - 1] + $sorted[$n / 2]) / 2), 0) }
  return [ordered]@{ ms = $values; min_ms = $sorted[0]; median_ms = $median; max_ms = $sorted[$n - 1]; spread_ms = $sorted[$n - 1] - $sorted[0] }
}

function Time-Script([string]$label, [string]$scriptPath, [string]$stageDir) {
  if (-not $cmd) { $report.workloads[$label] = @{ error = 'FreeCADCmd missing' }; return }
  if (-not (Test-Path $scriptPath)) { $report.workloads[$label] = @{ error = "script missing: $scriptPath" }; return }
  New-Item -ItemType Directory -Force $stageDir | Out-Null
  $copy = Join-Path $stageDir ((Split-Path $scriptPath -Leaf) -replace '\.py$', '-perf.py')
  Copy-Item $scriptPath $copy -Force
  $times = @()
  for ($i = 1; $i -le $Runs; $i++) {
    Clear-State "before $label run $i"
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    $pr = Start-Process $cmd.FullName -ArgumentList "-c","exec(open('$($copy -replace '\\','/')',encoding='utf-8').read())" -PassThru -RedirectStandardOutput "$stageDir/perf-out-$i.txt" -RedirectStandardError "$stageDir/perf-err-$i.txt"
    if (-not $pr.WaitForExit(600000)) { $pr.Kill(); $times += 600000 } else { $times += [int]$sw.ElapsedMilliseconds }
    "  $label run $i : $([int]$sw.ElapsedMilliseconds) ms exit $($pr.ExitCode)"
  }
  $report.workloads[$label] = Stats $times
}

function Time-ColdStart {
  if (-not $gui) { $report.workloads['cold_start_gui'] = @{ error = 'FreeCAD.exe missing' }; return }
  $times = @()
  for ($i = 1; $i -le $Runs; $i++) {
    Clear-State "before cold start run $i"
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    $pr = Start-Process $gui.FullName -PassThru
    $seen = $false
    while ($sw.ElapsedMilliseconds -lt 180000) {
      Start-Sleep -Milliseconds 200
      $pr.Refresh()
      if ($pr.HasExited) { break }
      if ($pr.MainWindowTitle) { $seen = $true; break }
    }
    $ms = [int]$sw.ElapsedMilliseconds
    $times += $ms
    "  cold start run $i : $ms ms window $seen"
    if (-not $pr.HasExited) { $pr.Kill() }
    Start-Sleep 2
  }
  $s = Stats $times
  $s.window_seen = $true
  $report.workloads['cold_start_gui'] = $s
}

function Time-OurDxf([string]$label, [string]$dxfPath, [string]$stageDir) {
  if (-not $cmd) { $report.workloads[$label] = @{ error = 'FreeCADCmd missing' }; return }
  if (-not (Test-Path $dxfPath)) { $report.workloads[$label] = @{ error = "input missing: $dxfPath" }; return }
  New-Item -ItemType Directory -Force $stageDir | Out-Null
  $copy = Join-Path $stageDir 'perf_dxf_open.py'
  Copy-Item 'patches/v236/perf_dxf_open.py' $copy -Force
  $times = @(); $objects = @()
  for ($i = 1; $i -le $Runs; $i++) {
    Clear-State "before $label run $i"
    $env:PERF_DXF = (Resolve-Path $dxfPath).Path
    $env:PERF_OUT = (Join-Path $stageDir "dxf-open-$i.json")
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    $pr = Start-Process $cmd.FullName -ArgumentList "-c","exec(open('$($copy -replace '\\','/')',encoding='utf-8').read())" -PassThru -RedirectStandardOutput "$stageDir/perf-out-$i.txt" -RedirectStandardError "$stageDir/perf-err-$i.txt"
    if (-not $pr.WaitForExit(600000)) { $pr.Kill() }
    $ms = [int]$sw.ElapsedMilliseconds
    $times += $ms
    $j = if (Test-Path $env:PERF_OUT) { Get-Content $env:PERF_OUT -Raw -Encoding utf8 | ConvertFrom-Json } else { $null }
    if ($j) { $objects += "$($j.objects) objects in $($j.ms) ms" } else { $objects += 'no json' }
    "  $label run $i : wall $ms ms ; $($objects[-1])"
  }
  $s2 = Stats $times
  $s2.in_process = $objects
  $s2.input = $dxfPath
  $report.workloads[$label] = $s2
}

Time-OurDxf 'dxf_open_our_64kb_station_front' 'dist/v21h6/dxf216/station-Front.dxf' 'C:/seed/perf/ourdXf'
Time-ColdStart
Time-Script 'dxf_open_our_64kb' 'patches/v226/dxf_import_test.py' 'C:/seed/perf/dxf'
Time-Script 'dwg_open_our_4kb_and_heavy' 'patches/v230/dwg_import_test.py' 'C:/seed/perf/dwg'
Time-Script 'dxf_export_three_views' 'patches/v227/dxf_frame_test.py' 'C:/seed/perf/frame'
Time-Script 'dwg_export_experimental' 'patches/v233/dwg_export_test.py' 'C:/seed/perf/dwgexp'

$report.finished = (Get-Date).ToString('s')
$json = $report | ConvertTo-Json -Depth 6
[IO.File]::WriteAllText((Join-Path $OutDir 'timing.json'), $json, (New-Object System.Text.UTF8Encoding($false)))
$json
