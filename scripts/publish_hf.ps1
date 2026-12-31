<#
Dry-run Hugging Face Hub staging and upload script for QuantLab v2.0.
Uses the modern `hf` CLI (hf auth login, hf upload / hf upload-large-folder).
Does NOT upload anything automatically; prints the plan and requires typing YES.
#>
param(
    [string]$RepoId = "ZRayce/QuantLab-Qwen2.5-1.5B-Instruct-GGUF",
    [switch]$TopPicksOnly,
    [switch]$IncludeUncalibratedKQuants,
    [switch]$IncludeImatrixFile,
    [switch]$UseLargeFolder,
    [switch]$Private,
    [switch]$Execute
)

$ErrorActionPreference = "Stop"
$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$ArchiveDir = Join-Path $RepoRoot "models_archive"
$StageDir = Join-Path $RepoRoot "hf_release"
$ManifestPath = Join-Path $RepoRoot "metadata\MANIFEST.json"

if (-not (Test-Path $ManifestPath)) {
    throw "Missing metadata\MANIFEST.json. Run python scripts/build_manifest.py first."
}

$FilesToUpload = @(
    "qwen-1.5b-Q8_0.gguf",
    "qwen-1.5b-Q5_K_M-imatrix.gguf",
    "qwen-1.5b-Q4_K_M-imatrix.gguf",
    "qwen-1.5b-Q3_K_M.gguf",
    "qwen-1.5b-Q3_K_M-imatrix.gguf",
    "qwen-1.5b-IQ3_M-imatrix.gguf",
    "qwen-1.5b-IQ3_XS-imatrix.gguf",
    "qwen-1.5b-IQ3_M-embq4-imatrix.gguf",
    "qwen-1.5b-v1.3-IQ3_M-embq4.gguf",
    "qwen-1.5b-v1.3-IQ3_M-embq3.gguf",
    "qwen-1.5b-v1.3-surg-iq3xxs-attnQ4.gguf",
    "qwen-1.5b-v1.3-surg-swiglu-d2s-g2xs.gguf",
    "qwen-1.5b-v1.4-IQ3_M-embiq3xxs.gguf",
    "qwen-1.5b-v1.4-xray-486m.gguf",
    "qwen-1.5b-v1.5-auto-600m.gguf",
    "qwen-1.5b-v1.5-auto-525m.gguf",
    "qwen-1.5b-v1.5-auto-485m.gguf",
    "qwen-1.5b-v1.6-auto-560m.gguf",
    "qwen-1.5b-v1.6-auto-525m-no1b.gguf",
    "qwen-1.5b-v1.6-asym-495m.gguf",
    "qwen-1.5b-v1.6-auto-400m.gguf",
    "qwen-1.5b-v1.7-inv-auto-525m.gguf",
    "qwen-1.5b-v1.7-inv-auto-485m.gguf",
    "qwen-1.5b-v1.7-inv-auto-435m.gguf",
    "qwen-1.5b-v1.8-inv-auto-650m.gguf",
    "qwen-1.5b-v1.8-sel-525m.gguf",
    "qwen-1.5b-v1.8-sel-485m.gguf",
    "qwen-1.5b-v1.8-inv-auto-400m.gguf",
    "qwen-1.5b-v1.9-no1b-485m.gguf",
    "qwen-1.5b-v1.9-sel-435m.gguf",
    "qwen-1.5b-v2.0-onpolicy-sel-485m.gguf",
    "qwen-1.5b-v2.0-onpolicy-sel-435m.gguf",
    "qwen-1.5b-v2.0-onpolicy-sel-400m.gguf"
)
if ($TopPicksOnly) {
    $FilesToUpload = @(
        "qwen-1.5b-Q4_K_M-imatrix.gguf",
        "qwen-1.5b-v1.4-IQ3_M-embiq3xxs.gguf",
        "qwen-1.5b-v1.5-auto-525m.gguf",
        "qwen-1.5b-v1.8-sel-485m.gguf"
    )
}
if ($IncludeUncalibratedKQuants) {
    $FilesToUpload += @("qwen-1.5b-Q5_K_M.gguf", "qwen-1.5b-Q4_K_M.gguf")
}
if ($IncludeImatrixFile) {
    $FilesToUpload += @("qwen-1.5b-imatrix.gguf")
}

Write-Host "=== QuantLab v2.0 Hugging Face Upload Plan (Dry Run by Default) ==="
Write-Host "Target HF repo: $RepoId"
Write-Host "Visibility:     $(if ($Private) { 'private' } else { 'public' })"
Write-Host "Excluded:       Qwen2.5-1.5B-Instruct-f16.gguf (upstream base), results/f16_base.kld (logits .bin/.kld)"
Write-Host ""

$TotalBytes = [int64]0
Write-Host "Files planned for upload:"
foreach ($name in $FilesToUpload) {
    $p = Join-Path $ArchiveDir $name
    if (-not (Test-Path $p)) {
        Write-Host ("  [MISSING] {0}" -f $name)
    } else {
        $len = (Get-Item $p).Length
        $TotalBytes += $len
        Write-Host ("  [READY]   {0,-32} {1,8:N2} MiB" -f $name, ($len / 1MB))
    }
}
$ExtraDocs = @(
    @{ Src = (Join-Path $StageDir "README.md"); Dst = "README.md" },
    @{ Src = (Join-Path $RepoRoot "metadata\MANIFEST.json"); Dst = "metadata/MANIFEST.json" },
    @{ Src = (Join-Path $RepoRoot "metadata\SHA256SUMS.txt"); Dst = "metadata/SHA256SUMS.txt" }
)
foreach ($d in $ExtraDocs) {
    $status = if (Test-Path $d.Src) { "[READY]  " } else { "[MISSING]" }
    Write-Host ("  {0} {1}" -f $status, $d.Dst)
}
Write-Host ("Total model payload: {0:N3} GiB ({1:N0} bytes)" -f ($TotalBytes / 1GB), $TotalBytes)
Write-Host ""

Write-Host "Setup commands (run once if hf CLI is not installed):"
Write-Host "  pip install -U huggingface_hub"
Write-Host "  hf auth login"
Write-Host ""

$hfCmd = Get-Command "hf" -ErrorAction SilentlyContinue
if (-not $hfCmd) {
    Write-Host "Status: 'hf' CLI is NOT installed on this machine."
}

$RepoFlag = if ($Private) { "--private" } else { "" }
Write-Host "Exact commands that would run:"
Write-Host ("  hf repo create {0} --type model {1}" -f $RepoId, $RepoFlag).TrimEnd()
if ($UseLargeFolder) {
    Write-Host ("  hf upload-large-folder {0} ./hf_release --repo-type model" -f $RepoId)
    Write-Host "  (Note: copy or link the chosen .gguf files into hf_release/ first before using upload-large-folder.)"
} else {
    Write-Host ("  hf upload {0} ./hf_release/README.md README.md --repo-type model" -f $RepoId)
    Write-Host ("  hf upload {0} ./metadata/MANIFEST.json metadata/MANIFEST.json --repo-type model" -f $RepoId)
    Write-Host ("  hf upload {0} ./metadata/SHA256SUMS.txt metadata/SHA256SUMS.txt --repo-type model" -f $RepoId)
    foreach ($name in $FilesToUpload) {
        Write-Host ("  hf upload {0} ./models_archive/{1} {1} --repo-type model" -f $RepoId, $name)
    }
}

if (-not $Execute) {
    Write-Host ""
    Write-Host "Dry run complete. Nothing was uploaded. Re-run with -Execute when you are ready."
    exit 0
}

if (-not $hfCmd) {
    throw "'hf' CLI is not installed. Run: pip install -U huggingface_hub"
}

Write-Host ""
$confirm = Read-Host "Type YES to create/upload these files to Hugging Face ($RepoId)"
if ($confirm -cne "YES") {
    Write-Host "Cancelled. Nothing was uploaded."
    exit 0
}

Push-Location $RepoRoot
try {
    $createArgs = @("repo", "create", $RepoId, "--type", "model", "--exist-ok")
    if ($Private) { $createArgs += "--private" }
    & hf @createArgs
    & hf upload $RepoId "hf_release/README.md" "README.md" --repo-type model
    & hf upload $RepoId "metadata/MANIFEST.json" "metadata/MANIFEST.json" --repo-type model
    & hf upload $RepoId "metadata/SHA256SUMS.txt" "metadata/SHA256SUMS.txt" --repo-type model
    foreach ($name in $FilesToUpload) {
        $localPath = "models_archive/$name"
        if (Test-Path $localPath) {
            Write-Host "Uploading $name ..."
            & hf upload $RepoId $localPath $name --repo-type model
        }
    }
} finally {
    Pop-Location
}
