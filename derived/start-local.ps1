param(
  [switch]$Stop,
  [ValidateSet('pilot','candidate')][string]$Corpus = 'pilot',
  [switch]$DevelopmentGraph,
  [switch]$EvaluationControls,
  [ValidateSet('127.0.0.1','0.0.0.0')][string]$ApiHost = '127.0.0.1',
  [ValidateSet('qwen','gemma')][string]$Model
)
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
$embedUrl = if ($env:THESIS_EMBED_OLLAMA_URL) { $env:THESIS_EMBED_OLLAMA_URL.TrimEnd('/') } else { $ollamaUrl }
$modelLock = if ($Model -eq 'qwen') { Join-Path $base 'model_lock.json' }
             elseif ($Model -eq 'gemma') { Join-Path (Split-Path $base -Parent) 'physical-nodes\configs\model-secondary.json' }
             elseif ($env:THESIS_MODEL_LOCK) { $env:THESIS_MODEL_LOCK }
             else { Join-Path $base 'model_lock.json' }
$modelLock = (Resolve-Path -LiteralPath $modelLock).Path
$expectedGenerator = (Get-Content -Raw -LiteralPath $modelLock | ConvertFrom-Json).generator
$expectedEmbedding = Get-Content -Raw -LiteralPath (Join-Path $art 'build.json') | ConvertFrom-Json
try { $generatorModels = (Invoke-RestMethod "$ollamaUrl/api/tags" -TimeoutSec 5).models }
catch { throw "Generator Ollama must be reachable at $ollamaUrl" }
try { $embeddingModels = (Invoke-RestMethod "$embedUrl/api/tags" -TimeoutSec 5).models }
catch { throw "Embedding Ollama must be reachable at $embedUrl" }
if (-not ($generatorModels | Where-Object { $_.name -eq $expectedGenerator.name -and $_.digest -eq $expectedGenerator.digest })) {
  throw "Generator $($expectedGenerator.name) with pinned digest is missing at $ollamaUrl"
}
if (-not ($embeddingModels | Where-Object { $_.name -eq $expectedEmbedding.model -and $_.digest -eq $expectedEmbedding.model_digest })) {
  throw "Embedding model $($expectedEmbedding.model) with index digest is missing at $embedUrl"
}
if (Test-LocalPort 8001) {
  $running = Invoke-RestMethod 'http://127.0.0.1:8001/health' -TimeoutSec 5
  $runningProfile = if ($running.profile) { $running.profile } else { 'pilot' }
  if ($EvaluationControls) {
    try { Invoke-RestMethod 'http://127.0.0.1:8001/research/health' -TimeoutSec 5 | Out-Null }
    catch { throw 'Restart with -EvaluationControls to enable the research routes' }
  }
  if ($runningProfile -ne $Corpus) { throw "Search API is serving $runningProfile; stop it before starting $Corpus" }
  if ($running.model -ne $expectedGenerator.name -or $running.model_digest -ne $expectedGenerator.digest) { throw 'Search API is serving a different generator; stop it before restarting' }
  if ($running.embedding_model -ne $expectedEmbedding.model -or $running.embedding_digest -ne $expectedEmbedding.model_digest) {
    throw 'Search API is serving a different embedding index; stop it before restarting'
  }
  if ($running.service_endpoints.generator_ollama -ne $ollamaUrl -or $running.service_endpoints.embedding_ollama -ne $embedUrl) {
    throw 'Search API is serving a different Ollama topology; stop it before restarting'
  }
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
# Ollama servers are started separately; this script launches Chroma and the retrieval API.
$startedChroma = $false
$startedSearch = $false
if (-not (Test-LocalPort 8000)) {
  $chromaProcess = Start-Process -FilePath $chroma -ArgumentList @('run','--path',"`"$(Join-Path $art 'chroma')`"",'--host','127.0.0.1','--port','8000') -WorkingDirectory $base -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $art 'chroma.out.log') -RedirectStandardError (Join-Path $art 'chroma.err.log')
  $startedChroma = $true
}
if (-not (Test-LocalPort 8001)) {
  $previousProfile = $env:RETRIEVAL_PROFILE
  $previousDevelopmentGraph = $env:ENABLE_CANDIDATE_GRAPH_DEV
  $previousModelLock = $env:THESIS_MODEL_LOCK
  $env:RETRIEVAL_PROFILE = $Corpus
  $env:THESIS_MODEL_LOCK = $modelLock
  if ($DevelopmentGraph) { $env:ENABLE_CANDIDATE_GRAPH_DEV = '1' }
  else { Remove-Item Env:ENABLE_CANDIDATE_GRAPH_DEV -ErrorAction SilentlyContinue }
  try {
  $apiModule = if ($EvaluationControls) { 'evaluation_service:app' } else { 'search_api:app' }
  $searchProcess = Start-Process -FilePath $python -ArgumentList @('-m','uvicorn',$apiModule,'--host',$ApiHost,'--port','8001') -WorkingDirectory $base -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $art 'search.out.log') -RedirectStandardError (Join-Path $art 'search.err.log')
  } catch {
    if ($startedChroma) { Stop-Process -Id $chromaProcess.Id -ErrorAction SilentlyContinue }
    throw
  } finally {
    $env:RETRIEVAL_PROFILE = $previousProfile
    if ($null -eq $previousModelLock) { Remove-Item Env:THESIS_MODEL_LOCK -ErrorAction SilentlyContinue }
    else { $env:THESIS_MODEL_LOCK = $previousModelLock }
    if ($null -eq $previousDevelopmentGraph) { Remove-Item Env:ENABLE_CANDIDATE_GRAPH_DEV -ErrorAction SilentlyContinue }
    else { $env:ENABLE_CANDIDATE_GRAPH_DEV = $previousDevelopmentGraph }
  }
  $startedSearch = $true
}
$ready = $false
for ($attempt = 0; $attempt -lt 60; $attempt++) {
  try {
    if (Test-LocalPort 8000) {
      $health = Invoke-RestMethod 'http://127.0.0.1:8001/health' -TimeoutSec 2
      if ($health.status -eq 'ready' -and $health.model -eq $expectedGenerator.name -and
          $health.embedding_model -eq $expectedEmbedding.model -and
          $health.embedding_digest -eq $expectedEmbedding.model_digest -and
          $health.service_endpoints.generator_ollama -eq $ollamaUrl -and
          $health.service_endpoints.embedding_ollama -eq $embedUrl) { $ready = $true; break }
    }
  } catch { }
  Start-Sleep -Seconds 1
}
if (-not $ready) {
  if ($startedSearch) { Stop-Process -Id $searchProcess.Id -ErrorAction SilentlyContinue }
  if ($startedChroma) { Stop-Process -Id $chromaProcess.Id -ErrorAction SilentlyContinue }
  throw 'Service startup failed or timed out; newly started Chroma/API processes were stopped. Inspect derived/artifacts/*.err.log'
}
if ($startedChroma) { Set-Content (Join-Path $art 'chroma.pid') (Get-LocalListenerPid 8000) }
if ($startedSearch) { Set-Content (Join-Path $art 'search.pid') (Get-LocalListenerPid 8001) }
Write-Output "$Corpus corpus: generator $ollamaUrl, embedding $embedUrl, Chroma 8000, search API $ApiHost`:8001. Chroma and API run as hidden processes; stop with -Stop -Corpus $Corpus. Check http://127.0.0.1:8001/health"
