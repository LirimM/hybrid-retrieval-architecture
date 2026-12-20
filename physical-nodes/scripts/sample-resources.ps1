param(
  [Parameter(Mandatory)][ValidateSet('model','api')][string]$Node,
  [Parameter(Mandatory)][string]$Output,
  [int]$IntervalMilliseconds = 1000,
  [int]$EmbeddingPort = 0
)
$ErrorActionPreference = 'Stop'
if ($IntervalMilliseconds -lt 250) { throw 'Use an interval of at least 250 ms' }
$resolvedOutput = [System.IO.Path]::GetFullPath($Output)
if (Test-Path -LiteralPath $resolvedOutput) { throw "Refusing to overwrite $resolvedOutput" }
$port = if ($Node -eq 'model') { 11434 } else { 8001 }
$listener = Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction Stop | Select-Object -First 1
if (-not $listener) { throw "No listener found on port $port" }
$rootPid = [int]$listener.OwningProcess
$roots = @($rootPid)
if ($Node -eq 'api') {
  $chroma = Get-NetTCPConnection -State Listen -LocalPort 8000 -ErrorAction Stop | Select-Object -First 1
  if (-not $chroma) { throw 'No Chroma listener found on port 8000' }
  $roots += [int]$chroma.OwningProcess
  if ($EmbeddingPort -gt 0) {
    $embedding = Get-NetTCPConnection -State Listen -LocalPort $EmbeddingPort -ErrorAction Stop | Select-Object -First 1
    if (-not $embedding) { throw "No embedding Ollama listener found on port $EmbeddingPort" }
    $roots += [int]$embedding.OwningProcess
  }
}
$parent = Split-Path -Parent $resolvedOutput
New-Item -ItemType Directory -Path $parent -Force | Out-Null
'timestamp_utc,node,root_pid,pid,process,cpu_seconds,working_set_bytes,private_bytes' | Set-Content -LiteralPath $resolvedOutput -Encoding utf8
Write-Host "Sampling $Node listener PID $rootPid every $IntervalMilliseconds ms; press Ctrl+C to stop"
while ($true) {
  $processes = Get-CimInstance Win32_Process | Select-Object ProcessId,ParentProcessId
  $selected = [System.Collections.Generic.HashSet[int]]::new()
  foreach ($servicePid in $roots) { [void]$selected.Add($servicePid) }
  do {
    $before = $selected.Count
    foreach ($process in $processes) {
      if ($selected.Contains([int]$process.ParentProcessId)) { [void]$selected.Add([int]$process.ProcessId) }
    }
  } while ($selected.Count -gt $before)
  $stamp = [DateTime]::UtcNow.ToString('o')
  foreach ($samplePid in $selected) {
    $p = Get-Process -Id $samplePid -ErrorAction SilentlyContinue
    if ($p) {
      $row = [pscustomobject]@{
        timestamp_utc = $stamp; node = $Node; root_pid = $rootPid; pid = $samplePid
        process = $p.ProcessName; cpu_seconds = $p.CPU
        working_set_bytes = $p.WorkingSet64; private_bytes = $p.PrivateMemorySize64
      }
      $csv = $row | ConvertTo-Csv -NoTypeInformation | Select-Object -Last 1
      Add-Content -LiteralPath $resolvedOutput -Value $csv -Encoding utf8
    }
  }
  Start-Sleep -Milliseconds $IntervalMilliseconds
}
