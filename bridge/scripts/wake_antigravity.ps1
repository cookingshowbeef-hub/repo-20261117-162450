<#
  wake_antigravity.ps1 - tự đánh thức Antigravity IDE khi tới lượt của nó mà nó đứng yên.
  Chỉ đọc file trên máy + gõ phím vào cửa sổ Antigravity. KHÔNG gọi model hay API nào.

  Điều kiện gửi tin nhắc:
    - AGENT_BRIDGE.md: TURN = ANTIGRAVITY và đã qua NEXT_CHECK_AFTER
    - Không có hoạt động (file hội thoại Antigravity / AGENT_BRIDGE*.md / lần nhắc trước) trong -StallMin phút
      (tính từ mốc muộn nhất trong: hoạt động cuối, NEXT_CHECK_AFTER, lần nhắc cuối)
    - Máy không ai dùng >= -IdleMin phút (tránh giật cửa sổ khi người dùng đang làm việc)
    - Chưa nhắc quá -MaxNudges lần kể từ hoạt động cuối của Antigravity
  Cách gửi: đưa cửa sổ Antigravity lên trước, kiểm tra đúng cửa sổ đang ở trước, nhấn -FocusKeys
  (mặc định không nhấn gì: dùng ô chat đang có con trỏ), dán tin nhắn, Enter. Khôi phục clipboard.

  Tham số:
    -Once      : kiểm tra/gửi 1 lần rồi thoát (bỏ qua điều kiện stall/idle nếu kèm -Force)
    -DryRun    : chỉ in ra sẽ làm gì, không gõ phím
  Log: D:\4. bot\documentary\_bridge\wake_antigravity.log
#>
param(
  [double]$StallMin = 10,
  [double]$IdleMin = 3,
  [int]$MaxNudges = 3,
  [int]$IntervalSec = 60,
  [double]$MaxHours = 12,
  # Ctrl+Alt+Shift+F9 = antigravity.panel.focus ; Ctrl+Alt+Shift+F10 = toggleChatFocus khi chat chưa focus
  # (gán trong %APPDATA%\Antigravity IDE\User\keybindings.json). KHÔNG dùng '^l': trong editor nó chọn dòng
  # và lần dán sau đè lên file (sự cố batch.json 27/11).
  # 29/11: KHÔNG dùng Ctrl+Alt+Shift+F9/F10 nữa: chúng không vào được ô chat, và nghi trùng phím
  # "chuyển mã clipboard" của bộ gõ tiếng Việt làm tin dán bị mất dấu. Mặc định để trống, chỉ bấm chuột.
  [string]$FocusKeys = '',
  [bool]$ClickChat = $true,
  [int]$ChatOffsetX = 166,   # đo 08/12 trên máy này: cửa sổ phóng to R=1928,B=1040, ô chat ở (1762,937). Kéo rộng/hẹp khung chat bên phải thì phải đo lại
  [int]$ChatOffsetY = 103,
  [string]$MessageFile = '',   # file UTF-8 chứa tin nhắc (tiếng Việt qua -Message trên dòng lệnh bị mất dấu)
  [switch]$Once,
  [switch]$Force,
  [switch]$DryRun,
  [string]$Bridge = 'D:\4. bot\documentary\AGENT_BRIDGE.md',
  [string]$StateFile = 'D:\4. bot\documentary\_bridge\antigravity_nudge_state.json',
  [string]$LogFile = 'D:\4. bot\documentary\_bridge\wake_antigravity.log',
  [string]$Message = 'Đọc D:\4. bot\documentary\AGENT_BRIDGE.md: 20 dòng header và các [REVIEW]/[LỆNH]/[THÔNG BÁO] mới nhất ở cuối file. TURN đang là ANTIGRAVITY: tiếp tục việc đang dở theo đúng thứ tự trong bridge. Chỉ ghi bridge bằng PowerShell ([IO.File]::AppendAllText cho báo cáo, ReadAllLines/WriteAllLines cho 4 dòng header, in số dòng trước/sau), KHÔNG dùng công cụ edit của IDE lên AGENT_BRIDGE.md. Xong thì ghi báo cáo, đặt TURN: CLAUDE, NEXT_CHECK_AFTER: now. Không commit/push, không xoá file (chỉ chuyển vào _bridge\quarantine), không sửa trực tiếp trong Premiere/Resolve, không ghi đè timeline hay đồ họa cũ (luôn tạo bản _vN/.vN mới), không render bản cuối, không in key trong ~/.docpipe/keys.env.'
)

Add-Type -AssemblyName System.Windows.Forms
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class WakeWin {
  [StructLayout(LayoutKind.Sequential)]
  struct LASTINPUTINFO { public uint cbSize; public uint dwTime; }
  [DllImport("user32.dll")] static extern bool GetLastInputInfo(ref LASTINPUTINFO plii);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, int x, int y, uint d, UIntPtr e);
  public static double IdleSeconds() {
    LASTINPUTINFO l = new LASTINPUTINFO(); l.cbSize = (uint)Marshal.SizeOf(l);
    if (!GetLastInputInfo(ref l)) return -1;
    return ((uint)Environment.TickCount - l.dwTime) / 1000.0;
  }
  public static uint ForegroundPid() { uint p; GetWindowThreadProcessId(GetForegroundWindow(), out p); return p; }
}
'@

if ($MessageFile) { $Message = [IO.File]::ReadAllText($MessageFile, [Text.Encoding]::UTF8).Trim() }
$convDir = Join-Path $env:USERPROFILE '.gemini\antigravity\conversations'
$bridgeDir = Split-Path $Bridge

function Log($s) {
  $line = "{0:yyyy-MM-dd HH:mm:ss} | {1}" -f (Get-Date), $s
  Write-Host $line
  try { [IO.File]::AppendAllText($LogFile, $line + "`r`n", (New-Object Text.UTF8Encoding($false))) } catch {}
}

function Get-Header {
  try { $l = Get-Content -LiteralPath $Bridge -TotalCount 40 -Encoding UTF8 -ErrorAction Stop } catch { return $null }
  $h = @{ turn = $null; next = $null }
  foreach ($x in $l) {
    if (-not $h.turn -and $x -match '^TURN:\s*(\S+)') { $h.turn = $Matches[1] }
    if (-not $h.next -and $x -match '^NEXT_CHECK_AFTER:\s*(.+)$') {
      $v = $Matches[1].Trim()
      if ($v -match '^now') { $h.next = [datetime]::MinValue }
      else { try { $h.next = [datetime]::Parse(($v -replace '\s*\+\d\d:\d\d.*$','')) } catch { $h.next = [datetime]::MinValue } }
    }
  }
  return $h
}

function Get-LastActivity {
  $times = @()
  try { $times += (Get-ChildItem $convDir -File -ErrorAction Stop | Sort-Object LastWriteTime -Descending | Select-Object -First 1).LastWriteTime } catch {}
  try { $times += (Get-ChildItem $bridgeDir -Filter 'AGENT_BRIDGE*.md' -File | Sort-Object LastWriteTime -Descending | Select-Object -First 1).LastWriteTime } catch {}
  if ($times.Count -eq 0) { return (Get-Date) }
  return ($times | Sort-Object -Descending | Select-Object -First 1)
}

function Get-Nudges {
  if (-not (Test-Path $StateFile)) { return @() }
  try { $s = Get-Content $StateFile -Raw -Encoding UTF8 | ConvertFrom-Json; if ($s.nudges) { return @($s.nudges | ForEach-Object { [datetime]$_ }) } } catch {}
  return @()
}

function Save-Nudge($all) {
  $obj = @{ nudges = @($all | Sort-Object | Select-Object -Last 20 | ForEach-Object { $_.ToString('s') }) }
  [IO.File]::WriteAllText($StateFile, ($obj | ConvertTo-Json), (New-Object Text.UTF8Encoding($false)))
}

function Send-Nudge {
  $p = Get-Process | Where-Object { $_.MainWindowHandle -ne 0 -and $_.MainWindowTitle -match 'Antigravity' } | Select-Object -First 1
  if (-not $p) { Log 'SKIP: không thấy cửa sổ Antigravity'; return $false }
  if ($DryRun) { Log ("DRYRUN: sẽ gửi vào '{0}' (pid {1})" -f $p.MainWindowTitle, $p.Id); return $true }
  $h = $p.MainWindowHandle
  if ([WakeWin]::IsIconic($h)) { [void][WakeWin]::ShowWindow($h, 9) }
  # mẹo Alt để Windows cho phép đổi cửa sổ trước
  [WakeWin]::keybd_event(0x12, 0, 0, [UIntPtr]::Zero); [WakeWin]::keybd_event(0x12, 0, 2, [UIntPtr]::Zero)
  [void][WakeWin]::SetForegroundWindow($h)
  Start-Sleep -Milliseconds 700
  if ([WakeWin]::ForegroundPid() -ne [uint32]$p.Id) { Log 'SKIP: không đưa được Antigravity lên trước, không gõ phím'; return $false }
  $old = $null; try { $old = [System.Windows.Forms.Clipboard]::GetText() } catch {}
  [System.Windows.Forms.Clipboard]::SetText($Message)
  if ($FocusKeys -match '(^|\|)\^l$|^\^l(\||$)') { Log 'SKIP: FocusKeys ^l bị cấm (dán nhầm vào editor)'; return $false }
  foreach ($k in ($FocusKeys -split '\|')) { if ($k) { [System.Windows.Forms.SendKeys]::SendWait($k); Start-Sleep -Milliseconds 700 } }
  # Bấm chuột thẳng vào ô chat của panel Antigravity bên phải (đã kiểm 29/11: cách phím tắt không vào được ô chat).
  # Vị trí tương đối với góc dưới-phải cửa sổ: cách mép phải $ChatOffsetX px, cách đáy $ChatOffsetY px.
  if ($ClickChat) {
    $r = New-Object WakeWin+RECT; [void][WakeWin]::GetWindowRect($h, [ref]$r)
    $cx = $r.R - $ChatOffsetX; $cy = $r.B - $ChatOffsetY
    [void][WakeWin]::SetCursorPos($cx, $cy); Start-Sleep -Milliseconds 150
    [WakeWin]::mouse_event(2,0,0,0,[UIntPtr]::Zero); [WakeWin]::mouse_event(4,0,0,0,[UIntPtr]::Zero)
    Start-Sleep -Milliseconds 500
  }
  if ([WakeWin]::ForegroundPid() -ne [uint32]$p.Id) { Log 'SKIP: cửa sổ trước đã đổi, không dán'; return $false }
  [System.Windows.Forms.SendKeys]::SendWait('^v'); Start-Sleep -Milliseconds 400
  [System.Windows.Forms.SendKeys]::SendWait('~'); Start-Sleep -Milliseconds 300
  if ($old) { try { [System.Windows.Forms.Clipboard]::SetText($old) } catch {} }
  Log ("SENT: đã nhắc Antigravity (pid {0})" -f $p.Id)
  return $true
}

$deadline = (Get-Date).AddHours($MaxHours)
Log ("START stall={0}m idle={1}m max={2} once={3} force={4} dry={5}" -f $StallMin, $IdleMin, $MaxNudges, [bool]$Once, [bool]$Force, [bool]$DryRun)
while ((Get-Date) -lt $deadline) {
  $h = Get-Header
  $now = Get-Date
  if ($h -and $h.turn -eq 'ANTIGRAVITY' -and ($h.next -le $now)) {
    $act = Get-LastActivity
    $nudges = Get-Nudges
    $active = @($nudges | Where-Object { $_ -ge $act.AddSeconds(-5) })
    $ref = $act
    if ($h.next -gt $ref) { $ref = $h.next }
    if ($active.Count -gt 0) { $last = ($active | Sort-Object -Descending | Select-Object -First 1); if ($last -gt $ref) { $ref = $last } }
    $stall = ($now - $ref).TotalMinutes
    $idle = [WakeWin]::IdleSeconds() / 60
    if ($active.Count -ge $MaxNudges -and -not $Force) {
      Log ("GIVEUP: đã nhắc {0} lần, Antigravity không hoạt động lại" -f $active.Count); exit 5
    }
    if ($Force -or ($stall -ge $StallMin -and $idle -ge $IdleMin)) {
      if (Send-Nudge) { if (-not $DryRun) { Save-Nudge (@($nudges) + @(Get-Date)) } }
      if ($Once) { exit 0 }
    } elseif ($Once) { Log ("NOOP: stall {0:N0}m idle {1:N0}m" -f $stall, $idle); exit 0 }
  } elseif ($Once) { Log ("NOOP: TURN={0} NEXT={1}" -f $h.turn, $h.next); exit 0 }
  Start-Sleep -Seconds $IntervalSec
}
Log 'TIMEOUT'
exit 3
