param([ValidateSet('Install','Remove')][string]$Action='Install')
$ErrorActionPreference='Stop'
Import-Module ActiveDirectory
Import-Module GroupPolicy
$root='C:\LabFixtures\KillshotDomain'
$name='KSLABPC'
$mp=Get-MpComputerStatus -ErrorAction Stop
if (-not $mp.AntivirusEnabled -or -not $mp.RealTimeProtectionEnabled -or -not $mp.BehaviorMonitorEnabled) { throw 'Endpoint protection preflight failed' }
if ($Action -eq 'Remove') {
  if (Test-Path "$root\gpo-id.txt") {
    $id=(Get-Content "$root\gpo-id.txt" -Raw).Trim()
    if ($id) { Remove-GPO -Guid $id -Confirm:$false -ErrorAction SilentlyContinue }
  }
  Get-ADComputer -Filter "Name -eq '$name'" | Remove-ADComputer -Confirm:$false
  Remove-Item $root -Recurse -Force -ErrorAction SilentlyContinue
  [ordered]@{Action='Remove';Computer=$env:COMPUTERNAME;Removed=$true}|ConvertTo-Json -Compress
  exit 0
}
New-Item $root -ItemType Directory -Force | Out-Null
$computer=Get-ADComputer -Filter "Name -eq '$name'"
if (-not $computer) {
  $pw=ConvertTo-SecureString 'kslabpc' -AsPlainText -Force
  $computer=New-ADComputer -Name $name -SamAccountName "$name`$" -AccountPassword $pw -Enabled $true -Description 'LAB_ONLY Killshot pre2k fixture' -PassThru
}
Set-ADAccountControl -Identity $computer -PasswordNotRequired $true
$gpo=Get-GPO -Name 'Killshot LAB_ONLY Autologon Fixture' -ErrorAction SilentlyContinue
if (-not $gpo) { $gpo=New-GPO -Name 'Killshot LAB_ONLY Autologon Fixture' -Comment 'Synthetic module validation fixture; not linked' }
Set-Content "$root\gpo-id.txt" $gpo.Id.Guid
$domain=(Get-ADDomain).DNSRoot
$registryDir="C:\Windows\SYSVOL\sysvol\$domain\Policies\{$($gpo.Id.Guid)}\Machine\Preferences\Registry"
New-Item $registryDir -ItemType Directory -Force | Out-Null
$xml=@'
<?xml version="1.0" encoding="utf-8"?>
<RegistrySettings clsid="{A3CCFC41-DFDB-43A5-8D26-0FE8B954DA51}">
 <Registry clsid="{9CD4B2F4-923D-47f5-A062-E897DD1DAD50}" name="LAB_ONLY AutoLogon" status="LAB_ONLY AutoLogon">
  <Properties action="U" displayDecimal="0" default="0" hive="HKEY_LOCAL_MACHINE" key="SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon" name="DefaultUserName" type="REG_SZ" value="LAB_ONLY_USER" />
  <Properties action="U" displayDecimal="0" default="0" hive="HKEY_LOCAL_MACHINE" key="SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon" name="DefaultDomainName" type="REG_SZ" value="LAB_ONLY_DOMAIN" />
  <Properties action="U" displayDecimal="0" default="0" hive="HKEY_LOCAL_MACHINE" key="SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon" name="DefaultPassword" type="REG_SZ" value="LAB_ONLY_NOT_A_REAL_PASSWORD" />
 </Registry>
</RegistrySettings>
'@
Set-Content "$registryDir\Registry.xml" $xml -Encoding UTF8
$uac=(Get-ADComputer $name -Properties userAccountControl).userAccountControl
[ordered]@{Action='Install';Computer=$env:COMPUTERNAME;Pre2K="$name`$";UAC=$uac;GpoId=$gpo.Id.Guid;RegistryXml="$registryDir\Registry.xml";Defender=[ordered]@{AntivirusEnabled=$mp.AntivirusEnabled;RealTimeProtectionEnabled=$mp.RealTimeProtectionEnabled;BehaviorMonitorEnabled=$mp.BehaviorMonitorEnabled}}|ConvertTo-Json -Depth 3 -Compress
