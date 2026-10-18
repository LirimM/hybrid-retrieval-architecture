param([switch]$Stop)
$ErrorActionPreference = 'Stop'
$base = $PSScriptRoot
$python = Join-Path $base '.venv\Scripts\python.exe'
$chroma = Join-Path $base '.venv\Scripts\chroma.exe'
$art = Join-Path $base 'artifacts'
function Test-LocalPort([int]$port) {
  $tcp = [System.Net.Sockets.TcpClient]::new()
  try {
    $ar = $tcp.BeginConnect('127.0.0.1', $port, $null, $null)
    return $ar.AsyncWaitHandle.WaitOne(700) -and $tcp.Connected
  } catch { return $false } finally { $tcp.Dispose() }
}
function Get-LocalListenerPid([int]$port) {
  $line = netstat -ano -p tcp | Where-Object { $_ -match "^\s*TCP\s+127\.0\.0\.1:$port\s+\S+\s+LISTENING\s+(\d+)\s*$" } | Select-Object -First 1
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
if (-not (Test-Path (Join-Path $art 'build.json'))) { throw 'Build the index first: .\derived\.venv\Scripts\python.exe derived\pipeline.py build' }
if (-not (Test-Path $python) -or -not (Test-Path $chroma)) { throw 'Install derived/requirements.txt in derived/.venv first' }
try { Invoke-RestMethod 'http://127.0.0.1:11434/api/tags' -TimeoutSec 3 | Out-Null }
catch { throw 'Ollama must be running on 127.0.0.1:11434' }
# Three local processes: existing Ollama, Chroma server, retrieval API.
$startedChroma = $false
$startedSearch = $false
if (-not (Test-LocalPort 8000)) {
  $proc = Start-Process -FilePath $chroma -ArgumentList @('run','--path',"`"$(Join-Path $art 'chroma')`"",'--host','127.0.0.1','--port','8000') -WorkingDirectory $base -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $art 'chroma.out.log') -RedirectStandardError (Join-Path $art 'chroma.err.log')
  $startedChroma = $true
}
if (-not (Test-LocalPort 8001)) {
  $proc = Start-Process -FilePath $python -ArgumentList @('-m','uvicorn','search_api:app','--host','127.0.0.1','--port','8001') -WorkingDirectory $base -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $art 'search.out.log') -RedirectStandardError (Join-Path $art 'search.err.log')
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
Write-Output 'Ollama 11434, Chroma 8000, search API 8001. Check http://127.0.0.1:8001/health'
