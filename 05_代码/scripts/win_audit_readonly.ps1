# netops-security-lab - Windows read-only audit (D-15 / T13)
# Read-only: only Get-* / CIM queries. No registry writes, no service changes.
# Run: pwsh -NoProfile -File 05_代码\scripts\win_audit_readonly.ps1
# Output: evidence\m2_win_readonly_audit.json + evidence\m2_win_readonly_audit.txt

$ErrorActionPreference = 'Continue'
$code = Split-Path -Parent $PSScriptRoot
$proj = Split-Path -Parent $code
$ev = Join-Path $proj 'evidence'
if (-not (Test-Path $ev)) { New-Item -ItemType Directory -Path $ev | Out-Null }

$os = Get-CimInstance Win32_OperatingSystem
$hot = @(Get-HotFix | Sort-Object InstalledOn -Descending | Select-Object -First 5)
$fw = @(Get-NetFirewallProfile | ForEach-Object { "$($_.Name)=$($_.Enabled)" })
# SMB1 状态用注册表只读查询（Get-WindowsOptionalFeature -Online 需要管理员提权，只读口径下跳过）
$smb1 = Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Services\LanmanServer\Parameters' -Name 'SMB1' -ErrorAction SilentlyContinue
$def = Get-MpComputerStatus -ErrorAction SilentlyContinue
$admins = @(Get-LocalGroupMember -Group 'Administrators' -ErrorAction SilentlyContinue)
$rdp = Get-ItemProperty 'HKLM:\System\CurrentControlSet\Control\Terminal Server' -Name 'fDenyTSConnections' -ErrorAction SilentlyContinue
$listen = @(Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue)

$r = [ordered]@{}
$r['ts'] = Get-Date -Format 'yyyy-MM-dd HH:mm:ss'
$r['os'] = [string]$os.Caption
$r['version'] = [string]$os.Version
$r['hotfix_recent'] = @($hot | ForEach-Object { "$($_.HotFixID) $($_.InstalledOn)" })
$r['firewall'] = $fw
if ($null -ne $smb1 -and $null -ne $smb1.SMB1) { $r['smb1_state'] = "registry SMB1=$($smb1.SMB1)" } else { $r['smb1_state'] = 'registry SMB1 not set (default disabled)' }
if ($def) { $r['defender_realtime'] = [string]$def.RealTimeProtectionEnabled } else { $r['defender_realtime'] = 'unknown' }
if ($def) { $r['defender_signature_age_days'] = [string]$def.AntivirusSignatureAge } else { $r['defender_signature_age_days'] = 'unknown' }
$r['local_admin_count'] = [int]$admins.Count
if ($null -ne $rdp) { $r['rdp_disabled'] = [bool]$rdp.fDenyTSConnections } else { $r['rdp_disabled'] = 'unknown' }
$r['listening_tcp_count'] = [int]$listen.Count
$r['readonly'] = $true

$json = $r | ConvertTo-Json -Depth 4
Set-Content -Path (Join-Path $ev 'm2_win_readonly_audit.json') -Value $json -Encoding UTF8

$lines = @()
$lines += "Windows read-only audit $($r['ts']) (readonly=true)"
foreach ($k in $r.Keys) {
  $v = $r[$k]
  if ($v -is [array]) { $v = ($v -join '; ') }
  $lines += ([string]$k + ' = ' + [string]$v)
}
Set-Content -Path (Join-Path $ev 'm2_win_readonly_audit.txt') -Value $lines -Encoding UTF8

Write-Output ("[win_audit] os=$($r['os']) build=$($r['version']) hotfix=$($hot.Count) fw=$($fw -join ',') listen=$($listen.Count)")
if ($r['os'] -and $fw.Count -ge 1) {
    Write-Output ("RESULT: PASS win_audit_readonly=1 items=$($r.Keys.Count)")
    exit 0
} else {
    Write-Output "RESULT: FAIL E-10 win_audit_readonly=0"
    exit 1
}