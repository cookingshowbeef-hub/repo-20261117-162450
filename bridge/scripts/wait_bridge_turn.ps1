<#
  wait_bridge_turn.ps1 - chờ tới lượt của một agent trong các file AGENT_BRIDGE*.md.
  Chỉ đọc file trên máy, KHÔNG gọi model hay API nào.
  Script thoát (exit 0) khi một bridge có TURN: <Agent> và đã qua NEXT_CHECK_AFTER, đồng thời
    - phần header đã đổi so với lúc bắt đầu chờ, hoặc
    - NEXT_CHECK_AFTER từ chỗ chưa tới hạn (lúc bắt đầu) nay đã tới hạn.
  Hết -MaxHours mà chưa tới lượt thì thoát với exit 3 và in TIMEOUT; agent chạy lại script là được.

  Cách dùng:
    powershell -NoProfile -ExecutionPolicy Bypass -File "D:\4. bot\documentary\_bridge\scripts\wait_bridge_turn.ps1" -Agent CLAUDE
    powershell -NoProfile -ExecutionPolicy Bypass -File "D:\4. bot\documentary\_bridge\scripts\wait_bridge_turn.ps1" -Agent ANTIGRAVITY
#>
param(
  [Parameter(Mandatory = $true)][ValidateSet('CLAUDE', 'ANTIGRAVITY')][string]$Agent,
  [int]$IntervalSec = 45,
  [double]$MaxHours = 6,
  [string[]]$Files = @(
    'D:\4. bot\documentary\AGENT_BRIDGE.md'
  )
)

function Read-Header([string]$path) {
  try {
    $lines = Get-Content -LiteralPath $path -TotalCount 40 -Encoding UTF8 -ErrorAction Stop
  } catch { return $null }
  $turn = ($lines | Where-Object { $_ -match '^TURN:\s*(\S+)' } | Select-Object -First 1)
  if (-not $turn) { return $null }
  $t = ([regex]::Match($turn, '^TURN:\s*(\S+)')).Groups[1].Value
  $upd = ($lines | Where-Object { $_ -match '^UPDATED:' } | Select-Object -First 1)
  $nca = ($lines | Where-Object { $_ -match '^NEXT_CHECK_AFTER:' } | Select-Object -First 1)
  [pscustomobject]@{ Turn = $t; Updated = "$upd"; Next = "$nca"; Key = "$turn|$upd|$nca" }
}

function Test-Due([string]$nextLine) {
  if (-not $nextLine) { return $true }
  $v = ($nextLine -replace '^NEXT_CHECK_AFTER:\s*', '').Trim()
  if ($v -eq '' -or $v -match '^now') { return $true }
  $m = [regex]::Match($v, '(\d{4}-\d{2}-\d{2} \d{2}:\d{2})')
  if (-not $m.Success) { return $true }
  try {
    $dt = [datetime]::ParseExact($m.Groups[1].Value, 'yyyy-MM-dd HH:mm', $null)
    return ((Get-Date) -ge $dt)
  } catch { return $true }
}

$start = @{}
foreach ($f in $Files) {
  $h = Read-Header $f
  if ($h) { $start[$f] = [pscustomobject]@{ Key = $h.Key; Due = (Test-Due $h.Next) } }
}

$deadline = (Get-Date).AddHours($MaxHours)
while ((Get-Date) -lt $deadline) {
  foreach ($f in $Files) {
    $h = Read-Header $f
    if (-not $h -or $h.Turn -ne $Agent) { continue }
    $due = Test-Due $h.Next
    if (-not $due) { continue }
    $s = $start[$f]
    $changed = (-not $s) -or ($s.Key -ne $h.Key)
    $becameDue = $s -and ($s.Key -eq $h.Key) -and (-not $s.Due)
    if ($changed -or $becameDue) {
      Write-Output ("TURN_READY {0} | {1} | {2} | {3}" -f (Split-Path $f -Leaf), $h.Updated, $h.Next, (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))
      exit 0
    }
  }
  Start-Sleep -Seconds $IntervalSec
}
Write-Output ("TIMEOUT after {0}h at {1}" -f $MaxHours, (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))
exit 3
