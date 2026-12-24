param(
    [ValidateSet("cli", "server")]
    [string]$Mode = "",
    [string]$Model = "",
    [switch]$LowRam,
    [int]$Threads = 4,
    [int]$ContextSize = 0,
    [int]$Port = 8080,
    [string]$BindHost = "127.0.0.1"
)

$ErrorActionPreference = "Stop"
$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")

function Find-LlamaBinary {
    param([string]$ExeName)
    $cmd = Get-Command $ExeName -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $winget = Join-Path $env:LOCALAPPDATA "Microsoft\WinGet"
    if (Test-Path $winget) {
        $found = Get-ChildItem -Path $winget -Recurse -Filter $ExeName -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($found) { return $found.FullName }
    }
    throw "Could not find $ExeName on PATH or under WinGet Packages. Install llama.cpp first."
}

$Catalog = @(
    @{ File = "qwen-1.5b-Q5_K_M-imatrix.gguf";            Tier = "High (Recommended)"; BestFor = "Best everyday quality on 4-8 GB RAM laptops" },
    @{ File = "qwen-1.5b-Q4_K_M-imatrix.gguf";            Tier = "Balanced (Sweet spot)"; BestFor = "Strong quality under 1 GiB for chat and JSON" },
    @{ File = "qwen-1.5b-Q3_K_M-imatrix.gguf";            Tier = "Tiny / Low-RAM"; BestFor = "Solid 3-bit K-quant with imatrix; use with -LowRam" },
    @{ File = "qwen-1.5b-IQ3_M-imatrix.gguf";             Tier = "Small (v1.1 intact floor)"; BestFor = "741 MiB; keeps JSON math, code fixes, and sequences intact" },
    @{ File = "qwen-1.5b-v1.3-IQ3_M-embq4.gguf";          Tier = "Sub-700 MiB #1 Champion"; BestFor = "683 MiB; beats 741 MiB IQ3_M KLD/PPL, keeps JSON leftover=7 intact" },
    @{ File = "qwen-1.5b-v1.3-IQ3_M-embq3.gguf";          Tier = "654 MiB Champion (4/8 PS)"; BestFor = "654 MiB; 4/8 PS, 5/8 smoke, clean IndexError fix, 8.13 tok/s" },
    @{ File = "qwen-1.5b-v1.3-surg-iq3xxs-attnQ4.gguf";   Tier = "645 MiB Fast Surgical"; BestFor = "645 MiB; 9.97 tok/s CPU, crushes Q2_K KLD, 3/8 PS" },
    @{ File = "qwen-1.5b-v1.3-surg-swiglu-d2s-g2xs.gguf"; Tier = "527 MiB Ultra-Tiny"; BestFor = "527 MiB (82.1% shrink, 12.29 tok/s); 3/8 PS, 5/8 smoke, valid JSON" },
    @{ File = "qwen-1.5b-IQ3_XS-imatrix.gguf";            Tier = "Sub-700 MiB (v1.2)"; BestFor = "698 MiB; 87.1% top-token match, occasional JSON math slips" },
    @{ File = "qwen-1.5b-IQ3_M-embq4-imatrix.gguf";       Tier = "Sub-700 MiB (v1.2)"; BestFor = "683 MiB; v1.2 Wiki-only imatrix baseline (superseded by v1.3)" },
    @{ File = "qwen-1.5b-IQ3_XXS-imatrix.gguf";      Tier = "Ultra-small (Partial)"; BestFor = "638 MiB; coherent text and algebra, JSON math breaks" },
    @{ File = "qwen-1.5b-Q2_K-imatrix.gguf";         Tier = "Ultra-small (2-bit K)"; BestFor = "645 MiB; coherent algebra/sequence, weaker than IQ3_XXS" },
    @{ File = "qwen-1.5b-IQ2_M-imatrix.gguf";        Tier = "Extreme floor (573 MiB)"; BestFor = "Lowest build with coherent algebra and ~9.7 tok/s CPU decode" },
    @{ File = "qwen-1.5b-Q3_K_M.gguf";               Tier = "Tiny (uncalibrated)"; BestFor = "v1.0 baseline comparison (higher drift than imatrix)" },
    @{ File = "qwen-1.5b-Q4_K_M.gguf";               Tier = "Balanced (uncalibrated)"; BestFor = "v1.0 baseline comparison against Q4_K_M-imatrix" },
    @{ File = "qwen-1.5b-Q5_K_M.gguf";               Tier = "High (uncalibrated)"; BestFor = "v1.0 baseline comparison against Q5_K_M-imatrix" },
    @{ File = "qwen-1.5b-Q8_0.gguf";                 Tier = "Near-lossless"; BestFor = "Closest to F16 when you have extra RAM and disk" },
    @{ File = "Qwen2.5-1.5B-Instruct-f16.gguf";      Tier = "Reference F16"; BestFor = "Baseline reference only; heavy on 8 GB laptops" }
)

$Available = @()
foreach ($item in $Catalog) {
    $archPath = Join-Path $RepoRoot ("models_archive\" + $item.File)
    $modPath  = Join-Path $RepoRoot ("models\" + $item.File)
    $fullPath = $null
    if (Test-Path $archPath) { $fullPath = $archPath }
    elseif (Test-Path $modPath) { $fullPath = $modPath }
    if ($fullPath) {
        $sizeMiB = [math]::Round((Get-Item $fullPath).Length / 1MB, 1)
        $Available += [PSCustomObject]@{
            File    = $item.File
            Path    = $fullPath
            SizeMiB = $sizeMiB
            Tier    = $item.Tier
            BestFor = $item.BestFor
        }
    }
}

if ($Available.Count -eq 0) {
    throw "No runnable .gguf models found in models_archive\ or models\."
}

$Selected = $null
if ($Model -ne "") {
    $Selected = $Available | Where-Object { $_.File -eq $Model -or $_.File -like "*$Model*" } | Select-Object -First 1
    if (-not $Selected) {
        throw "Model '$Model' not found. Available: $($Available.File -join ', ')"
    }
} else {
    Write-Host ""
    Write-Host "QuantLab v1.1 Local Model Launcher (CPU-safe defaults)"
    Write-Host "Note: qwen-1.5b-imatrix.gguf is calibration data and is excluded from this menu."
    Write-Host ""
    for ($i = 0; $i -lt $Available.Count; $i++) {
        $m = $Available[$i]
        Write-Host ("  [{0}] {1,-32} {2,6:N1} MiB | {3}" -f ($i + 1), $m.File, $m.SizeMiB, $m.Tier)
        Write-Host ("      Best for: {0}" -f $m.BestFor)
    }
    Write-Host ""
    $choice = Read-Host "Pick a model number (1-$($Available.Count))"
    $idx = 0
    if (-not [int]::TryParse($choice, [ref]$idx) -or $idx -lt 1 -or $idx -gt $Available.Count) {
        throw "Invalid selection: $choice"
    }
    $Selected = $Available[$idx - 1]
}

if ($Mode -eq "") {
    Write-Host ""
    Write-Host "Launch mode:"
    Write-Host "  [1] Interactive chat (llama-cli)"
    Write-Host "  [2] OpenAI-compatible local server (llama-server on http://${BindHost}:${Port})"
    $mChoice = Read-Host "Pick mode (1 or 2, default 1)"
    if ($mChoice -eq "2") { $Mode = "server" } else { $Mode = "cli" }
}

if (-not $LowRam -and $ContextSize -eq 0) {
    $ramChoice = Read-Host "Use low-RAM profile (-c 512 -b 128 -ub 64)? (y/N)"
    if ($ramChoice -match "^[Yy]") { $LowRam = $true }
}

if ($ContextSize -le 0) {
    if ($LowRam) { $ContextSize = 512 } else { $ContextSize = 2048 }
}
$BatchSize = if ($LowRam) { 128 } else { 512 }
$UBatchSize = if ($LowRam) { 64 } else { 256 }

$CommonArgs = @(
    "-m", $Selected.Path,
    "-dev", "none",
    "-ngl", "0",
    "-t", "$Threads",
    "-fa", "off",
    "-c", "$ContextSize",
    "-b", "$BatchSize",
    "-ub", "$UBatchSize",
    "-lm", "mmap"
)

if ($Mode -eq "server") {
    $bin = Find-LlamaBinary "llama-server.exe"
    $argsList = $CommonArgs + @("--host", $BindHost, "--port", "$Port", "-np", "1")
    if ($LowRam) { $argsList += "--no-warmup" }
    Write-Host ""
    Write-Host "Starting llama-server: $($Selected.File) ($($Selected.SizeMiB) MiB)"
    Write-Host "API endpoint: http://${BindHost}:${Port}/v1/chat/completions"
    Write-Host "Flags: $($argsList -join ' ')"
    Write-Host "Press Ctrl+C to stop."
    Write-Host ""
    & $bin @argsList
} else {
    $bin = Find-LlamaBinary "llama-cli.exe"
    Write-Host ""
    Write-Host "Starting llama-cli: $($Selected.File) ($($Selected.SizeMiB) MiB)"
    Write-Host "Flags: $($CommonArgs -join ' ')"
    Write-Host "Type /exit or press Ctrl+C to quit."
    Write-Host ""
    & $bin @CommonArgs
}
