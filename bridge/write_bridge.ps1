# Claude's bridge writer: backs up, appends a UTF-8 entry file, sets the 4 header lines. Never edits anything else.
# usage: write_bridge.ps1 -EntryFile <utf8 .md> -Turn ANTIGRAVITY|CLAUDE|IDLE -Waiting "<khong dau>" [-Next now|"yyyy-MM-dd HH:mm +07:00"]
param([Parameter(Mandatory)][string]$EntryFile, [Parameter(Mandatory)][ValidateSet('CLAUDE','ANTIGRAVITY','IDLE')][string]$Turn,
      [Parameter(Mandatory)][string]$Waiting, [string]$Next = 'now', [string]$Bridge = 'D:\4. bot\documentary\AGENT_BRIDGE.md')
$enc = New-Object Text.UTF8Encoding $false
$ts = Get-Date -Format 'yyyyMMdd_HHmmss'; $now = Get-Date -Format 'yyyy-MM-dd HH:mm'
$bk = Join-Path (Split-Path $Bridge) "_bridge\backup\$ts"; New-Item -ItemType Directory -Force $bk | Out-Null; Copy-Item -LiteralPath $Bridge $bk
$before = ([IO.File]::ReadAllLines($Bridge, $enc)).Count
$text = [IO.File]::ReadAllText($EntryFile, [Text.Encoding]::UTF8).Replace('{NOW}', $now)
[IO.File]::AppendAllText($Bridge, "`n" + $text.TrimEnd() + "`n", $enc)
$l = [IO.File]::ReadAllLines($Bridge, $enc)
for ($i = 0; $i -lt [Math]::Min(20, $l.Count); $i++) {
  if ($l[$i] -match '^TURN:') { $l[$i] = "TURN: $Turn" }
  elseif ($l[$i] -match '^UPDATED:') { $l[$i] = "UPDATED: $now +07:00 by Claude" }
  elseif ($l[$i] -match '^WAITING_ON:') { $l[$i] = "WAITING_ON: $Waiting" }
  elseif ($l[$i] -match '^NEXT_CHECK_AFTER:') { $l[$i] = "NEXT_CHECK_AFTER: $Next" }
}
[IO.File]::WriteAllLines($Bridge, $l, $enc)
"lines before=$before after=$(([IO.File]::ReadAllLines($Bridge, $enc)).Count) backup=$bk"
