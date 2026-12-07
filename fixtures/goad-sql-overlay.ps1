param(
  [ValidateSet('Install','Remove')][string]$Action='Install',
  [string]$DomainLogin='NORTH\Administrator'
)
$ErrorActionPreference='Stop'
$instance='SQLEXPRESS'
$service='MSSQL$SQLEXPRESS'
$login=$DomainLogin
$mp=Get-MpComputerStatus -ErrorAction Stop
if (-not $mp.AntivirusEnabled -or -not $mp.RealTimeProtectionEnabled -or -not $mp.BehaviorMonitorEnabled) { throw 'Endpoint protection preflight failed' }
if ($Action -eq 'Remove') {
  $q="REVOKE IMPERSONATE ON LOGIN::sa FROM [$login]; IF IS_SRVROLEMEMBER('sysadmin',N'$login')=1 ALTER SERVER ROLE [sysadmin] DROP MEMBER [$login];"
  & sqlcmd -S ".\$instance" -E -b -Q $q
  [ordered]@{Action='Remove';Computer=$env:COMPUTERNAME;Instance=$instance;Removed=$true}|ConvertTo-Json -Compress
  exit 0
}
$map=Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Microsoft SQL Server\Instance Names\SQL'
$instanceId=$map.$instance
if (-not $instanceId) { throw 'SQLEXPRESS instance mapping not found' }
$paramPath="HKLM:\SOFTWARE\Microsoft\Microsoft SQL Server\$instanceId\MSSQLServer\Parameters"
$props=(Get-ItemProperty $paramPath).PSObject.Properties | Where-Object Name -match '^SQLArg\d+$'
$next=0
foreach($p in $props){$n=[int]($p.Name -replace 'SQLArg',''); if($n -ge $next){$next=$n+1}}
$argName="SQLArg$next"
$added=$false
try {
  Stop-Service 'SQLAgent$SQLEXPRESS' -Force -ErrorAction SilentlyContinue
  Stop-Service 'SQLBrowser' -Force -ErrorAction SilentlyContinue
  Stop-Service $service -Force
  New-ItemProperty $paramPath -Name $argName -Value '-mSQLCMD' -PropertyType String -Force | Out-Null
  $added=$true
  Start-Service $service
  $ready=$false
  for($i=0;$i -lt 30;$i++){
    Start-Sleep -Seconds 1
    & sqlcmd -S ".\$instance" -E -l 2 -Q 'SELECT 1' *> $null
    if($LASTEXITCODE -eq 0){$ready=$true;break}
  }
  if(-not $ready){throw 'SQL single-user recovery connection unavailable'}
  $q="IF NOT EXISTS(SELECT 1 FROM sys.server_principals WHERE name=N'$login') CREATE LOGIN [$login] FROM WINDOWS; ALTER SERVER ROLE [sysadmin] ADD MEMBER [$login]; GRANT IMPERSONATE ON LOGIN::sa TO [$login];"
  & sqlcmd -S ".\$instance" -E -b -Q $q
  if($LASTEXITCODE -ne 0){throw 'SQL fixture query failed'}
}
finally {
  if($added){Remove-ItemProperty $paramPath -Name $argName -ErrorAction SilentlyContinue}
  Stop-Service $service -Force -ErrorAction SilentlyContinue
  Start-Service $service
}
[ordered]@{Action='Install';Computer=$env:COMPUTERNAME;Instance=$instance;AdminLogin=$login;ImpersonationGrant='sa';Defender=[ordered]@{AntivirusEnabled=$mp.AntivirusEnabled;RealTimeProtectionEnabled=$mp.RealTimeProtectionEnabled;BehaviorMonitorEnabled=$mp.BehaviorMonitorEnabled}}|ConvertTo-Json -Depth 3 -Compress
