param(
  [Parameter(Mandatory)][ValidateSet('model','api')][string]$Node,
  [Parameter(Mandatory)][string]$Output,
  [int]$IntervalMilliseconds = 1000,
  [int]$EmbeddingPort = 0,
  [string]$ExperimentId = '',
  [ValidateSet('wifi','ethernet','unspecified')][string]$NetworkLink = 'unspecified',
  [string]$PeerAddress = '',
  [string]$NetworkInterfaceAlias = ''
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
$ports = @($port)
if ($Node -eq 'api') {
  $chroma = Get-NetTCPConnection -State Listen -LocalPort 8000 -ErrorAction Stop | Select-Object -First 1
  if (-not $chroma) { throw 'No Chroma listener found on port 8000' }
  $roots += [int]$chroma.OwningProcess
  $ports += 8000
  if ($EmbeddingPort -gt 0) {
    $embedding = Get-NetTCPConnection -State Listen -LocalPort $EmbeddingPort -ErrorAction Stop | Select-Object -First 1
    if (-not $embedding) { throw "No embedding Ollama listener found on port $EmbeddingPort" }
    $roots += [int]$embedding.OwningProcess
    $ports += $EmbeddingPort
  }
}
$parent = Split-Path -Parent $resolvedOutput
New-Item -ItemType Directory -Path $parent -Force | Out-Null
$metadataPath = [System.IO.Path]::ChangeExtension($resolvedOutput, 'metadata.json')
if (Test-Path -LiteralPath $metadataPath) { throw "Refusing to overwrite $metadataPath" }
$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
$os = Get-CimInstance Win32_OperatingSystem
$computer = Get-CimInstance Win32_ComputerSystem
$adapter = if ($NetworkInterfaceAlias) { Get-NetAdapter -Name $NetworkInterfaceAlias -ErrorAction Stop } else { $null }
$gpuCommand = Get-Command nvidia-smi -ErrorAction SilentlyContinue
$ollamaCommand = Get-Command ollama -ErrorAction SilentlyContinue
$pythonCommand = Get-Command python -ErrorAction SilentlyContinue
$commit = git -C (Join-Path $PSScriptRoot '..\..') rev-parse HEAD
[pscustomobject]@{
  schema = 'physical_node_sampler_v1'
  node = $Node
  experiment_id = $ExperimentId
  network_link = $NetworkLink
  peer_address = $PeerAddress
  started_at_utc = [DateTime]::UtcNow.ToString('o')
  interval_milliseconds = $IntervalMilliseconds
  service_ports = $ports
  root_pids = $roots
  git_commit = $commit.Trim()
  os = [System.Environment]::OSVersion.VersionString
  powershell_version = $PSVersionTable.PSVersion.ToString()
  python_version = if ($pythonCommand) { (& $pythonCommand.Source '--version' 2>&1 | Select-Object -First 1).ToString() } else { $null }
  ollama_version = if ($ollamaCommand) { (& $ollamaCommand.Source '--version' 2>&1 | Select-Object -First 1).ToString() } else { $null }
  cpu = $cpu.Name.Trim()
  logical_processors = [int]$cpu.NumberOfLogicalProcessors
  physical_memory_bytes = [int64]$os.TotalVisibleMemorySize * 1024
  computer_manufacturer = $computer.Manufacturer
  computer_model = $computer.Model
  network_interface = $NetworkInterfaceAlias
  network_link_speed = if ($adapter) { $adapter.LinkSpeed } else { $null }
  gpu = if ($gpuCommand) { (& $gpuCommand.Source '--query-gpu=name,driver_version,memory.total' '--format=csv,noheader,nounits' 2>$null | Select-Object -First 1) } else { $null }
} | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $metadataPath -Encoding utf8
'timestamp_utc,node,experiment_id,root_pid,pid,process,cpu_seconds,working_set_bytes,private_bytes,system_available_bytes,system_total_bytes,system_cpu_percent,network_bytes_sent,network_bytes_received,gpu_util_percent,gpu_memory_used_mib,gpu_power_watts' | Set-Content -LiteralPath $resolvedOutput -Encoding utf8
Write-Host "Sampling $Node listener PID $rootPid every $IntervalMilliseconds ms; press Ctrl+C to stop"
while ($true) {
  $processes = Get-CimInstance Win32_Process | Select-Object ProcessId,ParentProcessId
  $memory = Get-CimInstance Win32_OperatingSystem
  $systemCpu = (Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average).Average
  $network = if ($NetworkInterfaceAlias) { Get-NetAdapterStatistics -Name $NetworkInterfaceAlias -ErrorAction Stop } else { $null }
  $gpuValues = @('','','')
  if ($gpuCommand) {
    $gpuLine = & $gpuCommand.Source '--query-gpu=utilization.gpu,memory.used,power.draw' '--format=csv,noheader,nounits' 2>$null | Select-Object -First 1
    if ($gpuLine) { $gpuValues = @($gpuLine -split ',\s*') }
  }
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
        timestamp_utc = $stamp; node = $Node; experiment_id = $ExperimentId
        root_pid = $rootPid; pid = $samplePid
        process = $p.ProcessName; cpu_seconds = $p.CPU
        working_set_bytes = $p.WorkingSet64; private_bytes = $p.PrivateMemorySize64
        system_available_bytes = [int64]$memory.FreePhysicalMemory * 1024
        system_total_bytes = [int64]$memory.TotalVisibleMemorySize * 1024
        system_cpu_percent = $systemCpu
        network_bytes_sent = if ($network) { $network.SentBytes } else { $null }
        network_bytes_received = if ($network) { $network.ReceivedBytes } else { $null }
        gpu_util_percent = $gpuValues[0]; gpu_memory_used_mib = $gpuValues[1]
        gpu_power_watts = $gpuValues[2]
      }
      $csv = $row | ConvertTo-Csv -NoTypeInformation | Select-Object -Last 1
      Add-Content -LiteralPath $resolvedOutput -Value $csv -Encoding utf8
    }
  }
  Start-Sleep -Milliseconds $IntervalMilliseconds
}
