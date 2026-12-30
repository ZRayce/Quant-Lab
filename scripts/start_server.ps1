param(
    [string]$Model = "qwen-1.5b-Q4_K_M-imatrix.gguf",
    [string]$BindHost = "127.0.0.1",
    [int]$Port = 8080,
    [int]$Threads = 4,
    [int]$ContextSize = 0,
    [switch]$LowRam,
    [switch]$KvQuant
)

$ErrorActionPreference = "Stop"
$Launcher = Join-Path $PSScriptRoot "run_model.ps1"
$Params = @{
    Mode     = "server"
    Model    = $Model
    BindHost = $BindHost
    Port     = $Port
    Threads  = $Threads
}
if ($ContextSize -gt 0) { $Params["ContextSize"] = $ContextSize }
if ($LowRam) { $Params["LowRam"] = $true }
if ($KvQuant) { $Params["KvQuant"] = $true }
& $Launcher @Params
