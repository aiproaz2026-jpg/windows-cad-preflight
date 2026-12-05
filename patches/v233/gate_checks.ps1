# Gate result checks, in one place, so a probe workflow can run exactly what the build workflow runs.
# Usage: pwsh gate_checks.ps1 -Gate pump -ResultFile C:/seed/pumpimp228/result.json
param(
  [Parameter(Mandatory = $true)][string]$Gate,
  [Parameter(Mandatory = $true)][string]$ResultFile
)
$script:bad = @()
function Fail([string]$m) { $script:bad += $m; Write-Host ("CHECK FAIL: " + $m) }

if (-not (Test-Path $ResultFile)) {
  Fail ("no result file at " + $ResultFile)
} else {
  $r = Get-Content $ResultFile -Raw -Encoding utf8 | ConvertFrom-Json
  if (-not $r.done) { Fail 'done is not true' }
  if (-not $r.ok) { Fail 'ok is not true' }
  if ($r.error) { Fail ('error: ' + [string]$r.error) }

  if ($Gate -eq 'pump') {
    if ($r.parse_files -ne 4) { Fail ('parse_files is ' + [string]$r.parse_files + ', expected 4') }
    if ($r.steps.dialog.rows -ne 6) { Fail ('confirmation table rows ' + [string]$r.steps.dialog.rows + ', expected 6') }
    if ($r.steps.command.points_in_json -ne 6) { Fail ('saved curve points ' + [string]$r.steps.command.points_in_json + ', expected 6') }
    if ($r.steps.command.csv_lines -ne 7) { Fail ('saved csv lines ' + [string]$r.steps.command.csv_lines + ', expected 7') }
    if (-not $r.steps.v218_kept.ok) { Fail 'the v218 pump curve command is missing' }
  }

  if ($Gate -eq 'dwgexp') {
    $n4 = @($r.steps.v2004.files).Count
    if ($n4 -ne 3) { Fail ('v2004 files ' + [string]$n4 + ', expected 3') }
    if (-not $r.steps.v2004.checks.read_back) { Fail 'a written r2004 dwg did not read back' }
    if (-not $r.steps.v2004.checks.dxf_source_kept) { Fail 'the dxf source was not kept' }
    if (-not $r.steps.v2004.checks.message_experimental) { Fail 'the result message does not say experimental' }
    $n0 = @($r.steps.v2000.files).Count
    if ($n0 -ne 3) { Fail ('v2000 files ' + [string]$n0 + ', expected 3') }
    $n7 = @($r.steps.v2007.files).Count
    if ($n7 -ne 3) { Fail ('v2007 files ' + [string]$n7 + ', expected 3') }
    if (-not $r.steps.missing_tool.ok) { Fail 'the no converter case did not warn and write nothing' }
    if (-not $r.steps.bundle_fallback.ok) { Fail 'the bundled converter was not found when the override folder is empty' }
  }

  if ($Gate -eq 'dwgimp') {
    if (-not $r.steps.converter.ok) { Fail 'the bundled converter is missing' }
    if ($r.steps.foreign.objects -lt 3) { Fail ('foreign dwg objects ' + [string]$r.steps.foreign.objects + ', expected 3 or more') }
    if ($r.steps.heavy.objects -lt 2) { Fail ('heavy dwg objects ' + [string]$r.steps.heavy.objects + ', expected 2 or more') }
    if ($r.steps.broken.message_kind -ne 'WARN') { Fail 'a broken dwg did not raise the Arabic warning' }
  }

  if ($Gate -eq 'frame') {
    $nf = @($r.steps.structure.files).Count
    if ($nf -lt 1) { Fail 'no complete DXF was written' }
  }

  if ($Gate -eq 'dxfcmd') {
    $nc = @($r.steps.command_three.files).Count
    if ($nc -ne 3) { Fail ('dxf command files ' + [string]$nc + ', expected 3') }
    if (-not $r.steps.frame.ok) { Fail 'the written DXF is not a complete frame' }
  }
}

if ($script:bad.Count -gt 0) {
  throw ("gate checks failed: " + ($script:bad -join '; '))
}
Write-Host ("GATE CHECKS PASS: " + $Gate)
