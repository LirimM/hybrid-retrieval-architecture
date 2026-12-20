param(
  [Parameter(Mandatory)][ValidateSet('Generator','Embedding')][string]$Role,
  [ValidateSet('qwen','gemma')][string]$Model = 'qwen',
  [string]$BindAddress = '127.0.0.1',
  [int]$Port = 0
)
$ErrorActionPreference = 'Stop'
if ($Port -eq 0) { $Port = if ($Role -eq 'Generator') { 11434 } else { 11435 } }
if ($Port -lt 1 -or $Port -gt 65535) { throw 'Port must be between 1 and 65535' }
$ip = $null
if (-not [System.Net.IPAddress]::TryParse($BindAddress, [ref]$ip) -or
    $ip.AddressFamily -ne [System.Net.Sockets.AddressFamily]::InterNetwork) {
  throw 'BindAddress must be a numeric IPv4 address'
}
$octets = $ip.GetAddressBytes()
$private = ($BindAddress -eq '127.0.0.1' -or $octets[0] -eq 10 -or
            ($octets[0] -eq 172 -and $octets[1] -ge 16 -and $octets[1] -le 31) -or
            ($octets[0] -eq 192 -and $octets[1] -eq 168))
if (-not $private) { throw 'BindAddress must be loopback or a private LAN IPv4 address' }
if (Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue) {
  throw "Port $Port already has a listener; stop that Ollama instance before starting this role"
}
if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) { throw 'Install Ollama and put ollama on PATH first' }
$previousHost = $env:OLLAMA_HOST
$previousLoaded = $env:OLLAMA_MAX_LOADED_MODELS
$previousParallel = $env:OLLAMA_NUM_PARALLEL
$env:OLLAMA_HOST = "${BindAddress}:$Port"
$env:OLLAMA_MAX_LOADED_MODELS = '1'
$env:OLLAMA_NUM_PARALLEL = '1'
$name = if ($Role -eq 'Embedding') { 'nomic-embed-text:latest' }
        elseif ($Model -eq 'gemma') { 'gemma4:e2b-it-qat' }
        else { 'qwen3.5:4b' }
Write-Host "$Role Ollama at http://${BindAddress}:$Port; required model $name. Foreground process; press Ctrl+C to stop."
try { & ollama serve }
finally {
  if ($null -eq $previousHost) { Remove-Item Env:OLLAMA_HOST -ErrorAction SilentlyContinue } else { $env:OLLAMA_HOST = $previousHost }
  if ($null -eq $previousLoaded) { Remove-Item Env:OLLAMA_MAX_LOADED_MODELS -ErrorAction SilentlyContinue } else { $env:OLLAMA_MAX_LOADED_MODELS = $previousLoaded }
  if ($null -eq $previousParallel) { Remove-Item Env:OLLAMA_NUM_PARALLEL -ErrorAction SilentlyContinue } else { $env:OLLAMA_NUM_PARALLEL = $previousParallel }
}
