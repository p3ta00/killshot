param([ValidateSet('Install','Remove')][string]$Action='Install')
$ErrorActionPreference='Stop'
$root='C:\LabFixtures\Killshot'
$userRoot='C:\Users\killshot_fixture'
$mp=Get-MpComputerStatus -ErrorAction Stop
if (-not $mp.AntivirusEnabled -or -not $mp.RealTimeProtectionEnabled -or -not $mp.BehaviorMonitorEnabled) {
  throw 'Endpoint protection preflight failed; refusing to modify fixture'
}
if ($Action -eq 'Remove') {
  Remove-Item $root -Recurse -Force -ErrorAction SilentlyContinue
  Remove-Item $userRoot -Recurse -Force -ErrorAction SilentlyContinue
  Remove-Item 'HKLM:\SOFTWARE\KillshotLab' -Recurse -Force -ErrorAction SilentlyContinue
  if (Get-SmbShare -Name KillshotLab -ErrorAction SilentlyContinue) { Remove-SmbShare -Name KillshotLab -Force }
  [ordered]@{Action='Remove';Computer=$env:COMPUTERNAME;Removed=$true}|ConvertTo-Json -Compress
  exit 0
}
New-Item $root -ItemType Directory -Force | Out-Null
New-Item "$root\share" -ItemType Directory -Force | Out-Null
Set-Content "$root\share\LAB_ONLY_README.txt" 'Synthetic Killshot module validation artifact. No real credentials.'
if (-not (Get-SmbShare -Name KillshotLab -ErrorAction SilentlyContinue)) {
  New-SmbShare -Name KillshotLab -Path "$root\share" -ReadAccess Everyone | Out-Null
}
# File-discovery fixtures
New-Item "$userRoot\.aws" -ItemType Directory -Force | Out-Null
@('[killshot-lab]','aws_access_key_id = LAB_ONLY_NOT_A_REAL_KEY','aws_secret_access_key = LAB_ONLY_NOT_A_REAL_SECRET') | Set-Content "$userRoot\.aws\credentials"
New-Item "$userRoot\AppData\Roaming\Microsoft\Windows\PowerShell\PSReadLine" -ItemType Directory -Force | Out-Null
Set-Content "$userRoot\AppData\Roaming\Microsoft\Windows\PowerShell\PSReadLine\ConsoleHost_history.txt" 'Write-Output LAB_ONLY_KILLSHOT_HISTORY'
New-Item "$userRoot\AppData\Roaming\Notepad++\backup" -ItemType Directory -Force | Out-Null
Set-Content "$userRoot\AppData\Roaming\Notepad++\backup\new 1@LAB_ONLY.txt" 'LAB_ONLY KILLSHOT NOTEPAD++ FIXTURE'
New-Item "$root\KeePass" -ItemType Directory -Force | Out-Null
Set-Content "$root\KeePass\KeePass.config.xml" '<Configuration><Meta><Generator>Killshot LAB_ONLY</Generator></Meta></Configuration>'
Set-Content "$root\KeePass\LAB_ONLY.kdbx" 'LAB_ONLY discovery fixture; not a real KeePass database'
@('[Configuration\Security]','UseMasterPassword=0','','[Sessions\LAB_ONLY]','HostName=127.0.0.1','UserName=LAB_ONLY','FSProtocol=2') | Set-Content "$root\WinSCP.ini"
# Read-only registry-query fixture
New-Item 'HKLM:\SOFTWARE\KillshotLab' -Force | Out-Null
New-ItemProperty 'HKLM:\SOFTWARE\KillshotLab' -Name FixtureMarker -Value 'LAB_ONLY' -PropertyType String -Force | Out-Null
[ordered]@{
  Action='Install';Computer=$env:COMPUTERNAME;Root=$root;Share='KillshotLab';
  Defender=[ordered]@{AntivirusEnabled=$mp.AntivirusEnabled;RealTimeProtectionEnabled=$mp.RealTimeProtectionEnabled;BehaviorMonitorEnabled=$mp.BehaviorMonitorEnabled}
}|ConvertTo-Json -Depth 3 -Compress
