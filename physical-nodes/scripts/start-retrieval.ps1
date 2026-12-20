param(
  [switch]$Stop,
  [ValidateSet('qwen','gemma')][string]$Model = 'qwen',
  [string]$GeneratorUrl,
  [string]$EmbeddingUrl = 'http://127.0.0.1:11435',
  [ValidateSet('127.0.0.1','0.0.0.0')][string]$ApiHost = '127.0.0.1',
  [switch]$LowMemory
)
$ErrorActionPreference = 'Stop'
$startLocal = Join-Path $PSScriptRoot '..\..\derived\start-local.ps1'
if ($Stop) { & $startLocal -Stop -Corpus candidate; return }
if (-not $GeneratorUrl) { throw 'Specify -GeneratorUrl, even when using one laptop' }
foreach ($url in @($GeneratorUrl, $EmbeddingUrl)) {
  $parsed = $null
  if ($url -notmatch '^http://[^/:?#]+:[0-9]{1,5}/?$' -or
      -not [System.Uri]::TryCreate($url, [System.UriKind]::Absolute, [ref]$parsed) -or
      $parsed.Port -lt 1 -or $parsed.Port -gt 65535) {
    throw "Endpoint must be an HTTP origin with a host and port: $url"
  }
}
$previousGenerator = $env:THESIS_OLLAMA_URL
$previousEmbedding = $env:THESIS_EMBED_OLLAMA_URL
$previousMemory = $env:THESIS_LOW_MEMORY
$previousTimeout = $env:THESIS_OLLAMA_TIMEOUT
$env:THESIS_OLLAMA_URL = $GeneratorUrl.TrimEnd('/')
$env:THESIS_EMBED_OLLAMA_URL = $EmbeddingUrl.TrimEnd('/')
$env:THESIS_OLLAMA_TIMEOUT = '600'
if ($LowMemory) { $env:THESIS_LOW_MEMORY = '1' }
else { Remove-Item Env:THESIS_LOW_MEMORY -ErrorAction SilentlyContinue }
Write-Host "Starting candidate retrieval for $Model with generator $env:THESIS_OLLAMA_URL and embeddings $env:THESIS_EMBED_OLLAMA_URL."
Write-Host 'Chroma and the retrieval API will run as hidden processes; use start-retrieval.ps1 -Stop to stop them.'
try { & $startLocal -Corpus candidate -EvaluationControls -ApiHost $ApiHost -Model $Model }
finally {
  if ($null -eq $previousGenerator) { Remove-Item Env:THESIS_OLLAMA_URL -ErrorAction SilentlyContinue } else { $env:THESIS_OLLAMA_URL = $previousGenerator }
  if ($null -eq $previousEmbedding) { Remove-Item Env:THESIS_EMBED_OLLAMA_URL -ErrorAction SilentlyContinue } else { $env:THESIS_EMBED_OLLAMA_URL = $previousEmbedding }
  if ($null -eq $previousMemory) { Remove-Item Env:THESIS_LOW_MEMORY -ErrorAction SilentlyContinue } else { $env:THESIS_LOW_MEMORY = $previousMemory }
  if ($null -eq $previousTimeout) { Remove-Item Env:THESIS_OLLAMA_TIMEOUT -ErrorAction SilentlyContinue } else { $env:THESIS_OLLAMA_TIMEOUT = $previousTimeout }
}
