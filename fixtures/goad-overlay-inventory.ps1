$mp=Get-MpComputerStatus -ErrorAction SilentlyContinue
$roles=Get-WindowsFeature -ErrorAction SilentlyContinue | Where-Object Installed | ForEach-Object Name
$apps=@()
foreach($p in @('HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*','HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*')) {
  $apps += Get-ItemProperty $p -ErrorAction SilentlyContinue | Where-Object DisplayName | ForEach-Object DisplayName
}
[ordered]@{
  Computer=$env:COMPUTERNAME
  OS=(Get-CimInstance Win32_OperatingSystem).Caption
  Build=(Get-CimInstance Win32_OperatingSystem).BuildNumber
  Defender=[ordered]@{
    AntivirusEnabled=$mp.AntivirusEnabled
    RealTimeProtectionEnabled=$mp.RealTimeProtectionEnabled
    BehaviorMonitorEnabled=$mp.BehaviorMonitorEnabled
    TamperProtected=$mp.IsTamperProtected
  }
  Roles=$roles
  Applications=($apps | Sort-Object -Unique)
  Services=(Get-Service | Where-Object {$_.Name -match 'MSSQL|Veeam|SMS|CertSvc|W3SVC|WinRM'} | ForEach-Object {[ordered]@{Name=$_.Name;Status="$($_.Status)"}})
} | ConvertTo-Json -Depth 5 -Compress
