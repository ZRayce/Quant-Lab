param(
    [ValidateSet("cli", "server")]
    [string]$Mode = "",
    [string]$Model = "",
    [switch]$LowRam,
    [switch]$KvQuant,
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
    @{ File = "qwen-1.5b-v1.3-IQ3_M-embq3.gguf";          Tier = "654 MiB (4/8 PS, 845 MiB RAM)"; BestFor = "654 MiB; 4/8 PS, 5/8 smoke, clean IndexError fix, 8.13 tok/s" },
    @{ File = "qwen-1.5b-v1.4-IQ3_M-embiq3xxs.gguf";      Tier = "643 MiB #1 Daily-Usable (7/8 battery)"; BestFor = "643 MiB; 14/20 deep, 7/8 battery (exec Python + 3-fact 1.5K RAG in 883 MiB @4K)" },
    @{ File = "qwen-1.5b-v1.6-auto-560m.gguf";             Tier = "560 MiB Auto-Pareto (4/8 PS, 6/8 battery)"; BestFor = "560 MiB; 736 MiB @4K q8_0, 4/8 PS, 11/20 deep, 6/8 battery" },
    @{ File = "qwen-1.5b-v1.5-auto-600m.gguf";             Tier = "600 MiB Auto-Pareto (729 MiB RAM)"; BestFor = "600 MiB; KLD 0.2480 (-14.5% vs v1.3 605 MiB), 12/20 deep eval, 3/8 PS" },
    @{ File = "qwen-1.5b-v1.5-auto-525m.gguf";             Tier = "525 MiB #1 Ultra-Tiny (6/8 battery)"; BestFor = "525 MiB (82.2% shrink); 12/20 deep, 6/8 battery, 701 MiB @4K q8_0 RAG" },
    @{ File = "qwen-1.5b-v1.6-auto-525m-no1b.gguf";        Tier = "525 MiB No-1-Bit (6/8 battery)"; BestFor = "525 MiB; KLD 0.4589, 11/20 deep, 6/8 battery, 701 MiB @4K q8_0 RAG" },
    @{ File = "qwen-1.5b-v1.8-sel-485m.gguf";             Tier = "485 MiB sGPSQ CHAMPION (6/8 battery, 9/20 deep)"; BestFor = "485 MiB (660 MiB @4K q8_0); -8.6% held-out KLD (+0 B, 4 iq1_s gates), dedupe 3/3 + 3-fact RAG" },
    @{ File = "qwen-1.5b-v1.9-no1b-485m.gguf";            Tier = "485 MiB No-1-Bit (10/20 deep, 4/8 battery)"; BestFor = "485 MiB (649 MiB @4K q8_0); -9.3% held-out KLD (0 iq1_s), trails sel-485m on RAG/tool (4/8)" },
    @{ File = "qwen-1.5b-v1.9-sel-435m.gguf";             Tier = "435 MiB sGPSQ Record (-11.1% held-out KLD)"; BestFor = "435 MiB (616 MiB @4K q8_0, 6.78x shrink); PPL 30.45 held-out (+0 B, 10 gates); research only" },
    @{ File = "qwen-1.5b-v2.0-onpolicy-sel-485m.gguf";    Tier = "485 MiB v2.0 On-Policy sGPSQ (5/8 battery)"; BestFor = "485 MiB (661 MiB @4K q8_0); KLD 0.7146 held-out, clamp 4/4 + 3/3 RAG (sel-485m still 6/8)" },
    @{ File = "qwen-1.5b-v2.0-onpolicy-sel-435m.gguf";    Tier = "435 MiB v2.0 On-Policy (6/20 deep, 2/8 bat)"; BestFor = "435 MiB (615 MiB @4K q8_0); lifted deep 4->6/20, research only" },
    @{ File = "qwen-1.5b-v2.0-onpolicy-sel-400m.gguf";    Tier = "400 MiB v2.0 On-Policy (4/20 deep, 1/8 bat)"; BestFor = "400 MiB (519 MiB @4K q8_0); lifted deep 2->4/20, lost 3/3 RAG; research only" },
    @{ File = "qwen-1.5b-v1.8-sel-525m.gguf";             Tier = "525 MiB sGPSQ #1 KLD (0.4679 4c, 5/8 battery)"; BestFor = "525 MiB (701 MiB @4K q8_0); beats auto-525m (-6.3% KLD) & no-1bit (0.4732) (+0 B, 2 gates)" },
    @{ File = "qwen-1.5b-v1.8-inv-auto-650m.gguf";        Tier = "650 MiB GPSQ (11/20 deep, 6/8 battery)"; BestFor = "650 MiB (951 MiB @4K q8_0); KLD 0.1881 4c, clamp 4/4, dedupe 3/3, 3-fact RAG" },
    @{ File = "qwen-1.5b-v1.8-inv-auto-400m.gguf";        Tier = "400 MiB GPSQ Record (7.38x, RAG-only)"; BestFor = "400 MiB (577 MiB @4K q8_0); -8.4% KLD vs auto-400m, passes 3-fact RAG (not math/code)" },
    @{ File = "qwen-1.5b-v1.6-asym-495m.gguf";             Tier = "485.5 MiB #1 Sub-500 (10/20 deep!)"; BestFor = "485.5 MiB (83.5% shrink); 10/20 deep, 661 MiB @4K RAG (chat/RAG, not code)" },
    @{ File = "qwen-1.5b-v1.7-inv-auto-485m.gguf";         Tier = "485 MiB GPSQ Zero-Byte Winner (661 MiB @4K)"; BestFor = "485 MiB; beats auto-485m on 4-chunk KLD/PPL/top-1 (+0 B), 7/20 deep, 4/8 battery" },
    @{ File = "qwen-1.5b-v1.7-inv-auto-525m.gguf";         Tier = "525 MiB GPSQ Zero-Byte (700 MiB @4K)"; BestFor = "525 MiB; beats auto-525m on 4-chunk KLD (-4.7%) & PPL (-2.5%) (+0 B); 9/20 deep" },
    @{ File = "qwen-1.5b-v1.7-inv-auto-435m.gguf";         Tier = "435 MiB GPSQ Extreme Record (-7.7% KLD)"; BestFor = "435 MiB; PPL 26.34 vs 29.20 (4-chunk), 1/8 PS (comb=36); research only" },
    @{ File = "qwen-1.5b-v1.6-auto-400m.gguf";             Tier = "400 MiB Extreme Record (7.38x shrink)"; BestFor = "400 MiB; 15.1x lower PPL vs IQ1_S (32.5 vs 491.3); research only" },
    @{ File = "qwen-1.5b-v1.3-surg-iq3xxs-attnQ4.gguf";   Tier = "645 MiB Fast Surgical"; BestFor = "645 MiB; 9.97 tok/s CPU, crushes Q2_K KLD, 3/8 PS" },
    @{ File = "qwen-1.5b-v1.3-surg-swiglu-d2s-g2xs.gguf"; Tier = "527 MiB Ultra-Tiny (606 MiB RAM)"; BestFor = "527 MiB (82.1% shrink, 12.29 tok/s); 10/20 deep eval, 5/8 held-out, 5/8 smoke" },
    @{ File = "qwen-1.5b-v1.5-auto-485m.gguf";             Tier = "485 MiB Sub-500 Auto Record (612 MiB RAM)"; BestFor = "485 MiB; KLD 0.6646 (-36.4% vs IQ2_XXS); research only (4/20 deep eval)" },
    @{ File = "qwen-1.5b-v1.4-xray-486m.gguf";            Tier = "486 MiB X-Ray Research (629 MiB RAM)"; BestFor = "486 MiB; -33.6% KLD vs IQ2_XXS, research only (2/8 held-out)" },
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
    Write-Host "QuantLab v2.0 Local Model Launcher (CPU-safe defaults)"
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
    "-fa", $(if ($KvQuant) { "on" } else { "off" }),
    "-c", "$ContextSize",
    "-b", "$BatchSize",
    "-ub", "$UBatchSize",
    "-lm", "mmap"
)
if ($KvQuant) {
    # Verified in v1.5: q8_0 KV passes 4K needle recall at 797 MiB RAM and 2x faster decode than f16 (avoid q4_0).
    $CommonArgs += @("-ctk", "q8_0", "-ctv", "q8_0")
}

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
