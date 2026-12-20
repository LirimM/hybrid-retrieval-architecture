param([switch]$Stop, [ValidateSet('pilot','candidate')][string]$Corpus = 'pilot', [switch]$DevelopmentGraph, [switch]$EvaluationControls, [ValidateSet('127.0.0.1','0.0.0.0')][string]$ApiHost = '127.0.0.1')
$ErrorActionPreference = 'Stop'
$base = $PSScriptRoot
$python = Join-Path $base '.venv\Scripts\python.exe'
$chroma = Join-Path $base '.venv\Scripts\chroma.exe'
$art = Join-Path $base 'artifacts'
if ($Corpus -eq 'candidate') { $art = Join-Path $art 'candidate' }
function Test-LocalPort([int]$port) {
  $tcp = [System.Net.Sockets.TcpClient]::new()
  try {
    $ar = $tcp.BeginConnect('127.0.0.1', $port, $null, $null)
    return $ar.AsyncWaitHandle.WaitOne(700) -and $tcp.Connected
  } catch { return $false } finally { $tcp.Dispose() }
}
function Get-LocalListenerPid([int]$port) {
  $line = netstat -ano -p tcp | Where-Object { $_ -match "^\s*TCP\s+(?:127\.0\.0\.1|0\.0\.0\.0):$port\s+\S+\s+LISTENING\s+(\d+)\s*$" } | Select-Object -First 1
  if ($line -and $line -match 'LISTENING\s+(\d+)\s*$') { return [int]$Matches[1] }
  return $null
}
if ($Stop) {
  foreach ($entry in @(@('chroma.pid',8000),@('search.pid',8001))) {
    $name = $entry[0]
    $port = [int]$entry[1]
    $pidFile = Join-Path $art $name
    if (Test-Path $pidFile) {
      $savedPid = [int](Get-Content $pidFile)
      $listenerProcessId = Get-LocalListenerPid $port
      if ($listenerProcessId -and $listenerProcessId -eq $savedPid) {
        Stop-Process -Id $savedPid -ErrorAction SilentlyContinue
      }
      Remove-Item $pidFile
    }
  }
  return
}
if ($DevelopmentGraph -and $Corpus -ne 'candidate') { throw '-DevelopmentGraph requires -Corpus candidate' }
if ($EvaluationControls -and ($Corpus -ne 'candidate' -or $DevelopmentGraph)) {
  throw '-EvaluationControls requires -Corpus candidate with the frozen reviewed graph'
}
if (-not (Test-Path (Join-Path $art 'build.json'))) { throw "Build the $Corpus index first" }
if (-not (Test-Path $python) -or -not (Test-Path $chroma)) { throw 'Install derived/requirements.txt in derived/.venv first' }
$ollamaUrl = if ($env:THESIS_OLLAMA_URL) { $env:THESIS_OLLAMA_URL.TrimEnd('/') } else { 'http://127.0.0.1:11434' }
try { Invoke-RestMethod "$ollamaUrl/api/tags" -TimeoutSec 3 | Out-Null }
catch { throw "Ollama must be reachable at $ollamaUrl" }
$modelLock = if ($env:THESIS_MODEL_LOCK) { $env:THESIS_MODEL_LOCK } else { Join-Path $base 'model_lock.json' }
$expectedGenerator = (Get-Content -Raw -LiteralPath $modelLock | ConvertFrom-Json).generator
if (Test-LocalPort 8001) {
  $running = Invoke-RestMethod 'http://127.0.0.1:8001/health' -TimeoutSec 5
  $runningProfile = if ($running.profile) { $running.profile } else { 'pilot' }
  if ($EvaluationControls) {
    try { Invoke-RestMethod 'http://127.0.0.1:8001/research/health' -TimeoutSec 5 | Out-Null }
    catch { throw 'Restart with -EvaluationControls to enable the research routes' }
  }
  if ($runningProfile -ne $Corpus) { throw "Search API is serving $runningProfile; stop it before starting $Corpus" }
  if ($running.model -ne $expectedGenerator.name -or $running.model_digest -ne $expectedGenerator.digest) { throw 'Search API is serving a different generator; stop it before restarting' }
  $expectedKeepAlive = if ($env:THESIS_LOW_MEMORY -eq '1') { '0' } else { '30m' }
  if ([string]$running.generation_settings.keep_alive -ne $expectedKeepAlive) { throw 'Search API is serving a different memory mode; stop it before restarting' }
  if ($DevelopmentGraph -and $running.graph_status -ne 'provisional_development') { throw 'Candidate API is running without the development graph; stop it before restarting with -DevelopmentGraph' }
  if ($Corpus -eq 'candidate' -and -not $DevelopmentGraph -and
      (Test-Path (Join-Path $art 'reviewed_graph\graph_index.json')) -and
      $running.graph_status -ne 'author_reviewed') {
    throw 'Candidate API predates the reviewed graph; stop it before restarting System D'
  }
}
if ((Test-LocalPort 8000) -and -not (Test-LocalPort 8001)) {
  throw 'Chroma is already running without a search API; stop it before selecting a corpus profile'
}
# Three local processes: existing Ollama, Chroma server, retrieval API.
$startedChroma = $false
$startedSearch = $false
if (-not (Test-LocalPort 8000)) {
  $proc = Start-Process -FilePath $chroma -ArgumentList @('run','--path',"`"$(Join-Path $art 'chroma')`"",'--host','127.0.0.1','--port','8000') -WorkingDirectory $base -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $art 'chroma.out.log') -RedirectStandardError (Join-Path $art 'chroma.err.log')
  $startedChroma = $true
}
if (-not (Test-LocalPort 8001)) {
  $previousProfile = $env:RETRIEVAL_PROFILE
  $previousDevelopmentGraph = $env:ENABLE_CANDIDATE_GRAPH_DEV
  $env:RETRIEVAL_PROFILE = $Corpus
  if ($DevelopmentGraph) { $env:ENABLE_CANDIDATE_GRAPH_DEV = '1' }
  else { Remove-Item Env:ENABLE_CANDIDATE_GRAPH_DEV -ErrorAction SilentlyContinue }
  try {
  $apiModule = if ($EvaluationControls) { 'evaluation_service:app' } else { 'search_api:app' }
  $proc = Start-Process -FilePath $python -ArgumentList @('-m','uvicorn',$apiModule,'--host',$ApiHost,'--port','8001') -WorkingDirectory $base -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $art 'search.out.log') -RedirectStandardError (Join-Path $art 'search.err.log')
  } finally {
    $env:RETRIEVAL_PROFILE = $previousProfile
    if ($null -eq $previousDevelopmentGraph) { Remove-Item Env:ENABLE_CANDIDATE_GRAPH_DEV -ErrorAction SilentlyContinue }
    else { $env:ENABLE_CANDIDATE_GRAPH_DEV = $previousDevelopmentGraph }
  }
  $startedSearch = $true
}
for ($attempt = 0; $attempt -lt 30; $attempt++) {
  if ((Test-LocalPort 8000) -and (Test-LocalPort 8001)) { break }
  Start-Sleep -Seconds 1
}
if (-not (Test-LocalPort 8000) -or -not (Test-LocalPort 8001)) {
  throw 'Local service startup timed out; inspect derived/artifacts/*.err.log'
}
if ($startedChroma) { Set-Content (Join-Path $art 'chroma.pid') (Get-LocalListenerPid 8000) }
if ($startedSearch) { Set-Content (Join-Path $art 'search.pid') (Get-LocalListenerPid 8001) }
Write-Output "$Corpus corpus: Ollama $ollamaUrl, Chroma 8000, search API $ApiHost`:8001. Check http://127.0.0.1:8001/health"
