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
if ($Stop) {
  foreach ($name in @('chroma.pid','search.pid')) {
    $pidFile = Join-Path $art $name
    if (Test-Path $pidFile) {
      $savedPid = [int](Get-Content $pidFile)
      Stop-Process -Id $savedPid -ErrorAction SilentlyContinue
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
if (-not (Test-LocalPort 8000)) {
  $proc = Start-Process -FilePath $chroma -ArgumentList @('run','--path',"`"$(Join-Path $art 'chroma')`"",'--host','127.0.0.1','--port','8000') -WorkingDirectory $base -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $art 'chroma.out.log') -RedirectStandardError (Join-Path $art 'chroma.err.log')
  Set-Content (Join-Path $art 'chroma.pid') $proc.Id
}
if (-not (Test-LocalPort 8001)) {
  $proc = Start-Process -FilePath $python -ArgumentList @('-m','uvicorn','search_api:app','--host','127.0.0.1','--port','8001') -WorkingDirectory $base -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $art 'search.out.log') -RedirectStandardError (Join-Path $art 'search.err.log')
  Set-Content (Join-Path $art 'search.pid') $proc.Id
}
Write-Output 'Ollama 11434, Chroma 8000, search API 8001. Check http://127.0.0.1:8001/health'
