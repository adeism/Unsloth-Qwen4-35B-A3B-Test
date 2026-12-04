<#
.SYNOPSIS
  Kumpulkan spesifikasi mesin ke JSON untuk laporan benchmark.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts/collect_specs.ps1
  powershell -ExecutionPolicy Bypass -File scripts/collect_specs.ps1 -OutFile benchmarks/specs.json
#>
param(
    [string]$OutFile = "",
    [switch]$AsObject
)

$ErrorActionPreference = "Stop"

function Convert-SizeToGiB([UInt64]$Bytes) {
    [math]::Round($Bytes / 1GB, 1)
}

$os = Get-CimInstance Win32_OperatingSystem
$cs = Get-CimInstance Win32_ComputerSystem
$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
$board = Get-CimInstance Win32_BaseBoard
$gpus = Get-CimInstance Win32_VideoController

$gpuList = @()
foreach ($g in $gpus) {
    $entry = [ordered]@{
        name         = $g.Name
        driver       = $g.DriverVersion
        adapter_ram  = if ($g.AdapterRAM) { Convert-SizeToGiB $g.AdapterRAM } else { $null }
    }
    if ($g.Name -match "NVIDIA" -and (Get-Command nvidia-smi -ErrorAction SilentlyContinue)) {
        try {
            $line = (nvidia-smi --query-gpu=name,memory.total,driver_version,power.limit,compute_cap --format=csv,noheader,nounits -i 0) -split ","
            $entry["vram_mib"] = [double]$line[1].Trim()
            $entry["driver"] = $line[2].Trim()
            $entry["power_limit_w"] = [double]$line[3].Trim()
            $entry["compute_cap"] = $line[4].Trim()
        } catch { }
    }
    $gpuList += $entry
}

$disks = Get-CimInstance Win32_DiskDrive | ForEach-Object {
    [ordered]@{
        model   = $_.Model
        size_gb = [math]::Round($_.Size / 1GB, 0)
        type    = $_.MediaType
    }
}

$studio = $null
$studioExe = Join-Path $env:LOCALAPPDATA "Unsloth Studio (Desktop)\unsloth-studio.exe"
if (Test-Path $studioExe) {
    $vi = (Get-Item $studioExe).VersionInfo
    $studio = [ordered]@{
        path    = $studioExe
        version = $vi.ProductVersion
    }
}

$specs = [ordered]@{
    collected_at = (Get-Date).ToString("o")
    os = [ordered]@{
        caption = $os.Caption
        version = $os.Version
        build   = $os.BuildNumber
        arch    = $os.OSArchitecture
    }
    cpu = [ordered]@{
        name    = $cpu.Name.Trim()
        cores   = $cpu.NumberOfCores
        threads = $cpu.NumberOfLogicalProcessors
        max_mhz = $cpu.MaxClockSpeed
    }
    ram_gib = Convert-SizeToGiB $cs.TotalPhysicalMemory
    motherboard = [ordered]@{
        vendor  = $board.Manufacturer
        product = $board.Product
    }
    gpus = $gpuList
    disks = $disks
    unsloth_studio = $studio
}

if ($AsObject) {
    [pscustomobject]$specs
} elseif ($OutFile) {
    $dir = Split-Path -Parent $OutFile
    if ($dir -and -not (Test-Path $dir)) { New-Item -ItemType Directory -Path $dir | Out-Null }
    $json = $specs | ConvertTo-Json -Depth 8
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    $fullPath = [System.IO.Path]::GetFullPath($OutFile)
    [System.IO.File]::WriteAllText($fullPath, $json, $utf8NoBom)
    Write-Host "Spesifikasi disimpan ke $OutFile"
} else {
    $specs | ConvertTo-Json -Depth 8
}
