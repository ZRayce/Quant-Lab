<#
Prints Windows power state, free/total RAM, and top CPU/memory processes
before running QuantLab benchmarks. Works without elevated privileges.
#>
param(
    [int]$TopN = 8
)

Write-Host "=== QuantLab Pre-Benchmark Environment Check ==="
Write-Host ("Timestamp (UTC): {0}" -f (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ"))

# Power state via .NET SystemInformation (works even when CIM is restricted)
try {
    Add-Type -AssemblyName System.Windows.Forms -ErrorAction Stop
    $ps = [System.Windows.Forms.SystemInformation]::PowerStatus
    Write-Host ("Power line:      {0} | Battery: {1:P0} ({2})" -f $ps.PowerLineStatus, $ps.BatteryLifePercent, $ps.BatteryChargeStatus)
} catch {
    Write-Host "Power line:      (unavailable)"
}

# Active power plan via powercfg
try {
    $scheme = (powercfg /getactivescheme 2>$null) -join " "
    if ($scheme) { Write-Host ("Power scheme:    {0}" -f $scheme.Trim()) }
} catch {}

# RAM status via Win32 GlobalMemoryStatusEx (fallback to CIM)
$ramShown = $false
try {
    $code = @"
using System;
using System.Runtime.InteropServices;
public static class MemInfo {
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Auto)]
    public class MEMORYSTATUSEX {
        public uint dwLength;
        public uint dwMemoryLoad;
        public ulong ullTotalPhys;
        public ulong ullAvailPhys;
        public ulong ullTotalPageFile;
        public ulong ullAvailPageFile;
        public ulong ullTotalVirtual;
        public ulong ullAvailVirtual;
        public ulong ullAvailExtendedVirtual;
        public MEMORYSTATUSEX() { this.dwLength = (uint)Marshal.SizeOf(typeof(MEMORYSTATUSEX)); }
    }
    [DllImport("kernel32.dll", CharSet = CharSet.Auto, SetLastError = true)]
    public static extern bool GlobalMemoryStatusEx([In, Out] MEMORYSTATUSEX lpBuffer);
}
"@
    if (-not ("MemInfo" -as [type])) { Add-Type -TypeDefinition $code -ErrorAction Stop }
    $mem = New-Object MemInfo+MEMORYSTATUSEX
    if ([MemInfo]::GlobalMemoryStatusEx($mem)) {
        $totalMiB = [math]::Round($mem.ullTotalPhys / 1MB, 1)
        $availMiB = [math]::Round($mem.ullAvailPhys / 1MB, 1)
        $usedMiB  = [math]::Round($totalMiB - $availMiB, 1)
        Write-Host ("RAM:             {0:N1} MiB free / {1:N1} MiB total ({2}% used, {3:N1} MiB in use)" -f $availMiB, $totalMiB, $mem.dwMemoryLoad, $usedMiB)
        $ramShown = $true
        if ($availMiB -lt 1100) {
            Write-Host "WARNING: Less than 1100 MiB free RAM. Close heavy apps or use -LowRam with Q3_K_M-imatrix / IQ3_M-imatrix."
        }
    }
} catch {}

if (-not $ramShown) {
    try {
        $os = Get-CimInstance Win32_OperatingSystem -ErrorAction Stop
        $totalMiB = [math]::Round($os.TotalVisibleMemorySize / 1024, 1)
        $availMiB = [math]::Round($os.FreePhysicalMemory / 1024, 1)
        Write-Host ("RAM:             {0:N1} MiB free / {1:N1} MiB total" -f $availMiB, $totalMiB)
    } catch {
        Write-Host "RAM:             (unavailable in current shell)"
    }
}

Write-Host ""
Write-Host ("Top {0} processes by RAM (Working Set):" -f $TopN)
Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First $TopN Name, Id, @{Name="RAM_MiB";Expression={[math]::Round($_.WorkingSet64/1MB,1)}}, @{Name="CPU_s";Expression={[math]::Round(($_.CPU | ForEach-Object { if ($_ -ne $null) { $_ } else { 0 } }),1)}} | Format-Table -AutoSize

Write-Host ("Top {0} processes by cumulative CPU seconds:" -f $TopN)
Get-Process | Where-Object { $_.CPU -ne $null } | Sort-Object CPU -Descending | Select-Object -First $TopN Name, Id, @{Name="CPU_s";Expression={[math]::Round($_.CPU,1)}}, @{Name="RAM_MiB";Expression={[math]::Round($_.WorkingSet64/1MB,1)}} | Format-Table -AutoSize

Write-Host "Tip: For fair paired benchmarks, plug in AC power, select High Performance / Best Performance, and close Brave/VS Code/WebView2 apps if possible."
