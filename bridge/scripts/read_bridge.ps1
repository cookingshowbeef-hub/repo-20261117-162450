# Fast, low-token reader for AGENT_BRIDGE.md: prints 20-line header + last N ### [...] entries (~60 lines instead of 285+ KB).
# usage:
#   powershell -ExecutionPolicy Bypass -File "D:\4. bot\documentary\_bridge\scripts\read_bridge.ps1" [-Last 2] [-HeaderOnly]
param(
    [int]$Last = 2,
    [switch]$HeaderOnly,
    [string]$Bridge = 'D:\4. bot\documentary\AGENT_BRIDGE.md'
)
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
if (-not (Test-Path -LiteralPath $Bridge)) {
    Write-Error "Bridge file not found: $Bridge"
    exit 1
}
$enc = New-Object System.Text.UTF8Encoding $false
$bytes = [System.IO.File]::ReadAllBytes($Bridge)
$kb = [Math]::Round($bytes.Length / 1024.0, 1)
$lines = [System.IO.File]::ReadAllLines($Bridge, $enc)
$total = $lines.Count

Write-Output "=== BRIDGE META: $total lines | ${kb} KB ==="
if ($kb -ge 350) {
    Write-Output "WARNING: AGENT_BRIDGE.md is ${kb} KB (archive threshold: 400 KB -> move old entries to _bridge\archive\)"
}
$hdrEnd = [Math]::Min(20, $total) - 1
if ($hdrEnd -ge 0) {
    Write-Output "--- HEADER (1..$($hdrEnd + 1)) ---"
    $lines[0..$hdrEnd] | ForEach-Object { Write-Output $_ }
}
if ($HeaderOnly) { exit 0 }

$starts = New-Object System.Collections.Generic.List[int]
for ($i = 0; $i -lt $total; $i++) {
    if ($lines[$i] -match '^### \[') {
        $starts.Add($i)
    }
}
if ($starts.Count -eq 0) {
    $from = [Math]::Max(0, $total - 80)
    Write-Output "--- TAIL ($($from + 1)..$total) ---"
    $lines[$from..($total - 1)] | ForEach-Object { Write-Output $_ }
    exit 0
}
$pickIdx = [Math]::Max(0, $starts.Count - [Math]::Max(1, $Last))
$fromLine = $starts[$pickIdx]
Write-Output "--- LAST $($starts.Count - $pickIdx) ENTRIES (lines $($fromLine + 1)..$total of $total) ---"
$lines[$fromLine..($total - 1)] | ForEach-Object { Write-Output $_ }
