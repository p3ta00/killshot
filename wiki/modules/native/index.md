# Native Compatibility Modules

All 125 installed modules from `fixtures/nxc-runner-routing.json` have individual Killshot compatibility pages.

| Module | Route | Purpose | Evidence |
|---|---|---|---|
| [`adcs`](adcs.md) | `native-protocol` | Find PKI Enrollment Services in Active Directory and Certificate Templates Names | Retained evidence exists |
| [`add-computer`](add-computer.md) | `native-protocol` | Adds or deletes a domain computer | No independent live result retained |
| [`aws-credentials`](aws-credentials.md) | `provider-compatible` | Search for aws credentials files. | Retained evidence exists |
| [`backup_operator`](backup_operator.md) | `mixed` | Exploit user in backup operator group to dump NTDS @mpgn_x64 | No independent live result retained |
| [`badsuccessor`](badsuccessor.md) | `native-protocol` | Check if vulnerable to bad successor attack (DMSA) | Retained evidence exists |
| [`bitlocker`](bitlocker.md) | `native-protocol` | Enumerating BitLocker Status on target(s) If it is enabled or disabled. | Retained evidence exists |
| [`certipy-find`](certipy-find.md) | `native-protocol` | certipy find command with options to export the result to text/csv/json. Default: Show only vulnerable templates | Retained evidence exists |
| [`change-password`](change-password.md) | `native-protocol` | Change or reset user passwords via various protocols | No independent live result retained |
| [`coerce_plus`](coerce_plus.md) | `native-protocol` | Module to check if the Target is vulnerable to any coerce vulns. Set LISTENER IP for coercion. | No independent live result retained |
| [`daclread`](daclread.md) | `native-protocol` | Read and backup the Discretionary Access Control List of objects. Be careful, this module cannot read the DACLS recursively, see more explanation in the options. | No independent live result retained |
| [`dfscoerce`](dfscoerce.md) | `native-protocol` | [REMOVED] Module to check if the DC is vulnerable to DFSCoerce, credit to @filip_dragovic/@Wh04m1001 and @topotam | No independent live result retained |
| [`dns-nonsecure`](dns-nonsecure.md) | `native-protocol` | Detects DNS zones that allow nonsecure dynamic updates | Retained evidence exists |
| [`dpapi_hash`](dpapi_hash.md) | `native-protocol` | Remotely dump Dpapi hash based on masterkeys | No independent live result retained |
| [`drop-library-ms`](drop-library-ms.md) | `native-protocol` | Creates and uploads an arbitrary .library-ms on writable shares, leveraging CVE-2025-24054 for looting NTLMv2 hash | No independent live result retained |
| [`drop-sc`](drop-sc.md) | `native-protocol` | Drop a searchConnector-ms file on each writable share | No independent live result retained |
| [`dump-computers`](dump-computers.md) | `native-protocol` | Dumps FQDN and OS of all computers in the domain | No independent live result retained |
| [`efsr_spray`](efsr_spray.md) | `native-protocol` | [REMOVED] Tries to activate the EFSR service by creating a file with the encryption attribute on some available share. | No independent live result retained |
| [`empire_exec`](empire_exec.md) | `provider-compatible` | Uses Empire's RESTful API to generate a launcher for the specified listener and executes it | No independent live result retained |
| [`enable_cmdshell`](enable_cmdshell.md) | `native-protocol` | Enable or disable xp_cmdshell in MSSQL Server | Retained evidence exists |
| [`entra-id`](entra-id.md) | `native-protocol` | Find the Entra ID sync server | Retained evidence exists |
| [`enum_av`](enum_av.md) | `native-protocol` | Gathers information on all endpoint protection solutions installed on the the remote host(s) via LsarLookupNames (no privilege needed) | Retained evidence exists |
| [`enum_ca`](enum_ca.md) | `native-protocol` | Anonymously uses RPC endpoints to hunt for ADCS CAs | Retained evidence exists |
| [`enum_dns`](enum_dns.md) | `native-protocol` | Uses WMI to dump DNS from an AD DNS Server | No independent live result retained |
| [`enum_impersonate`](enum_impersonate.md) | `native-protocol` | Enumerate users with impersonation privileges | Retained evidence exists |
| [`enum_interfaces`](enum_interfaces.md) | `native-protocol` | Retrieve the list of network interfaces info (Name, IP Address, Subnet Mask, Default Gateway) from remote Windows registry (formerly --interfaces) | Retained evidence exists |
| [`enum_links`](enum_links.md) | `native-protocol` | Enumerate linked SQL Servers and their login configurations. | Retained evidence exists |
| [`enum_logins`](enum_logins.md) | `native-protocol` | Enumerate SQL Server logins (SQL, Domain, Local users) | Retained evidence exists |
| [`enum_trusts`](enum_trusts.md) | `native-protocol` | [REMOVED] Extract all Trust Relationships, Trusting Direction, and Trust Transitivity | No independent live result retained |
| [`eventlog_creds`](eventlog_creds.md) | `provider-compatible` | Extracting Credentials From Windows Logs (Event ID: 4688 and SYSMON) | No independent live result retained |
| [`exec_on_link`](exec_on_link.md) | `native-protocol` | Execute commands on a SQL Server linked server | Retained evidence exists |
| [`find-computer`](find-computer.md) | `native-protocol` | Finds computers in the domain via the provided text | Retained evidence exists |
| [`firefox`](firefox.md) | `native-protocol` | [REMOVED] Dump credentials from Firefox | No independent live result retained |
| [`get-desc-users`](get-desc-users.md) | `native-protocol` | Get description of the users. May contain password | Retained evidence exists |
| [`get-info-users`](get-info-users.md) | `native-protocol` | Get the info field of all users. May contain password | Retained evidence exists |
| [`get-network`](get-network.md) | `native-protocol` | Query all DNS records with the corresponding IP from the domain. | Retained evidence exists |
| [`get-unixUserPassword`](get-unixuserpassword.md) | `native-protocol` | Get unixUserPassword attribute from all users in ldap | Retained evidence exists |
| [`get-userPassword`](get-userpassword.md) | `native-protocol` | Get userPassword attribute from all users in ldap | Retained evidence exists |
| [`get_netconnections`](get_netconnections.md) | `native-protocol` | Uses WMI to query network connections. | Retained evidence exists |
| [`gpp_autologin`](gpp_autologin.md) | `native-protocol` | Searches the domain controller for registry.xml to find autologon information and returns the username and password. | Retained evidence exists |
| [`gpp_password`](gpp_password.md) | `native-protocol` | Retrieves the plaintext password and other information for accounts pushed through Group Policy Preferences. | No independent live result retained |
| [`gpp_privileges`](gpp_privileges.md) | `native-protocol` | Extracts privileges assigned via GPOs and resolves SIDs via LDAP. | Retained evidence exists |
| [`group-mem`](group-mem.md) | `native-protocol` | [REMOVED] Retrieves all the members within a Group | No independent live result retained |
| [`groupmembership`](groupmembership.md) | `native-protocol` | Query the groups to which a user belongs. | Retained evidence exists |
| [`handlekatz`](handlekatz.md) | `provider-compatible` | Get lsass dump using handlekatz64 and parse the result with pypykatz | No independent live result retained |
| [`hash_spider`](hash_spider.md) | `native-protocol` | Dump lsass recursively from a given hash using BH to find local admins | No independent live result retained |
| [`hyperv-host`](hyperv-host.md) | `native-protocol` | Performs a registry query on the VM to lookup its HyperV Host | No independent live result retained |
| [`iis`](iis.md) | `provider-compatible` | Checks for credentials in IIS Application Pool configuration files using appcmd.exe | No independent live result retained |
| [`impersonate`](impersonate.md) | `provider-compatible` | List and impersonate tokens to run command as locally logged on users | Retained evidence exists |
| [`install_elevated`](install_elevated.md) | `native-protocol` | Checks for AlwaysInstallElevated | Retained evidence exists |
| [`ioxidresolver`](ioxidresolver.md) | `native-protocol` | This module helps you to identify hosts that have additional active interfaces | Retained evidence exists |
| [`keepass_discover`](keepass_discover.md) | `provider-compatible` | Search for KeePass-related files and process. | Retained evidence exists |
| [`keepass_trigger`](keepass_trigger.md) | `provider-compatible` | Set up a malicious KeePass trigger to export the database in cleartext. | No independent live result retained |
| [`laps`](laps.md) | `native-protocol` | Retrieves all LAPS passwords which the account has read permissions for. | No independent live result retained |
| [`ldap-checker`](ldap-checker.md) | `native-protocol` | [REMOVED] Checks whether LDAP signing and channel binding are required and / or enforced | No independent live result retained |
| [`link_enable_cmdshell`](link_enable_cmdshell.md) | `native-protocol` | Enable or disable xp_cmdshell on a linked MSSQL server | Retained evidence exists |
| [`link_xpcmd`](link_xpcmd.md) | `native-protocol` | Run xp_cmdshell commands on a linked SQL server | Retained evidence exists |
| [`lockscreendoors`](lockscreendoors.md) | `native-protocol` | Detect Windows lock screen backdoors by checking FileDescriptions of accessibility binaries. | Retained evidence exists |
| [`lsassy`](lsassy.md) | `native-protocol` | Dump lsass and parse the result remotely with lsassy | No independent live result retained |
| [`maq`](maq.md) | `native-protocol` | Retrieves the MachineAccountQuota domain-level attribute | Retained evidence exists |
| [`masky`](masky.md) | `native-protocol` | Remotely dump domain user credentials via an ADCS and a KDC | No independent live result retained |
| [`met_inject`](met_inject.md) | `provider-compatible` | Downloads the Meterpreter stager and injects it into memory | No independent live result retained |
| [`mobaxterm`](mobaxterm.md) | `native-protocol` | Remotely dump MobaXterm credentials via RemoteRegistry or NTUSER.dat export | No independent live result retained |
| [`mremoteng`](mremoteng.md) | `native-protocol` | Dump mRemoteNG Passwords in AppData and in Desktop / Documents folders (digging recursively in them)  | No independent live result retained |
| [`ms17-010`](ms17-010.md) | `native-protocol` | MS17-010 - EternalBlue - NOT TESTED OUTSIDE LAB ENVIRONMENT | No independent live result retained |
| [`msol`](msol.md) | `provider-compatible` | Dump MSOL cleartext password and Entra ID credentials from the localDB on the Entra ID Connect Server | No independent live result retained |
| [`mssql_coerce`](mssql_coerce.md) | `native-protocol` | Execute SQL commands To interact with a specified LISTENER for coercion/exfiltration | No independent live result retained |
| [`mssql_priv`](mssql_priv.md) | `native-protocol` | Enumerate and exploit MSSQL privileges | Retained evidence exists |
| [`nanodump`](nanodump.md) | `native-protocol` | Get lsass dump using nanodump and parse the result with pypykatz | No independent live result retained |
| [`nopac`](nopac.md) | `native-protocol` | Check if the DC is vulnerable to CVE-2021-42278 and CVE-2021-42287 to impersonate DA from standard domain user | No independent live result retained |
| [`notepad`](notepad.md) | `provider-compatible` | Extracts content from Windows Notepad tab state binary files. | Retained evidence exists |
| [`notepad++`](notepad-2.md) | `native-protocol` | Extracts notepad++ unsaved files. | Retained evidence exists |
| [`ntds-dump-raw`](ntds-dump-raw.md) | `native-protocol` | Extracting the ntds.dit, SAM, and SYSTEM files from DC by accessing the raw hard drive. | No independent live result retained |
| [`ntdsutil`](ntdsutil.md) | `provider-compatible` | Dump NTDS with ntdsutil | No independent live result retained |
| [`ntlm_reflection`](ntlm_reflection.md) | `native-protocol` | Attempt to check if the OS is vulnerable to CVE-2025-33073 (NTLM Reflection attack) | No independent live result retained |
| [`ntlmv1`](ntlmv1.md) | `native-protocol` | Detect if lmcompatibilitylevel on the target is set to lower than 3 (which means ntlmv1 is enabled) | Retained evidence exists |
| [`obsolete`](obsolete.md) | `native-protocol` | Extract all obsolete operating systems from LDAP | Retained evidence exists |
| [`petitpotam`](petitpotam.md) | `native-protocol` | [REMOVED] Module to check if the DC is vulnerable to PetitPotam, credit to @topotam | No independent live result retained |
| [`pi`](pi.md) | `provider-compatible` | Run command as logged on users via Process Injection | Retained evidence exists |
| [`powershell_history`](powershell_history.md) | `native-protocol` | Extracts PowerShell history for all users and looks for sensitive commands. | Retained evidence exists |
| [`pre2k`](pre2k.md) | `native-protocol` | Identify pre-created computer accounts, save the results to a file, and obtain TGTs for each | Retained evidence exists |
| [`presence`](presence.md) | `native-protocol` | Traces Domain and Enterprise Admin presence in the target over SMB | Retained evidence exists |
| [`printerbug`](printerbug.md) | `native-protocol` | [REMOVED] Module to check if the Target is vulnerable to PrinterBug. Set LISTENER IP for coercion. | No independent live result retained |
| [`printnightmare`](printnightmare.md) | `native-protocol` | Check if host vulnerable to printnightmare | No independent live result retained |
| [`procdump`](procdump.md) | `provider-compatible` | Get lsass dump using procdump64 and parse the result with pypykatz | No independent live result retained |
| [`pso`](pso.md) | `native-protocol` | Module to get the Fine Grained Password Policy/PSOs | Retained evidence exists |
| [`putty`](putty.md) | `native-protocol` | Query the registry for users who saved ssh private keys in PuTTY. Download the private keys if found. | No independent live result retained |
| [`raisechild`](raisechild.md) | `native-protocol` | Compromise parent domain from child domain via trust abuse | No independent live result retained |
| [`rdcman`](rdcman.md) | `native-protocol` | Remotely dump Remote Desktop Connection Manager (sysinternals) credentials | No independent live result retained |
| [`rdp`](rdp.md) | `native-protocol` | Enables/Disables RDP | No independent live result retained |
| [`recent_files`](recent_files.md) | `native-protocol` | Extracts recently modified files | No independent live result retained |
| [`recyclebin`](recyclebin.md) | `native-protocol` | Lists and exports users' recycle bins | No independent live result retained |
| [`reg-query`](reg-query.md) | `native-protocol` | Performs a registry query on the machine | Retained evidence exists |
| [`reg-winlogon`](reg-winlogon.md) | `native-protocol` | Collect autologon credential stored in the registry | No independent live result retained |
| [`remote-uac`](remote-uac.md) | `native-protocol` | Enable or disable remote UAC | No independent live result retained |
| [`remove-mic`](remove-mic.md) | `native-protocol` | Check if host vulnerable to CVE-2019-1040 | No independent live result retained |
| [`runasppl`](runasppl.md) | `native-protocol` | Check if the registry value RunAsPPL is set or not | No independent live result retained |
| [`sccm`](sccm.md) | `native-protocol` | Find a SCCM infrastructure in the Active Directory | Retained evidence exists |
| [`sccm-recon6`](sccm-recon6.md) | `native-protocol` | Check if target is a Distribution point or Primary Site Server through winreg (RECON-6) | Retained evidence exists |
| [`schtask_as`](schtask_as.md) | `native-protocol` | Remotely execute a scheduled task as a logged on user | No independent live result retained |
| [`scuffy`](scuffy.md) | `native-protocol` | Creates and dumps an arbitrary .scf file with the icon property containing a UNC path to the declared SMB server against all writeable shares | No independent live result retained |
| [`security-questions`](security-questions.md) | `native-protocol` | Gets security questions and answers for users on computer | No independent live result retained |
| [`shadowcoerce`](shadowcoerce.md) | `native-protocol` | [REMOVED] Module to check if the target is vulnerable to ShadowCoerce, credit to @Shutdown and @topotam | No independent live result retained |
| [`shadowrdp`](shadowrdp.md) | `native-protocol` | Enables or disables shadow RDP | No independent live result retained |
| [`slinky`](slinky.md) | `native-protocol` | Creates windows shortcuts with the icon attribute containing a URI to the specified  server (default SMB) in all shares with write permissions | No independent live result retained |
| [`smbghost`](smbghost.md) | `native-protocol` | Module to check for the SMB dialect 3.1.1 and compression capability of the host, which is an indicator for the SMBGhost vulnerability (CVE-2020-0796). | No independent live result retained |
| [`snipped`](snipped.md) | `native-protocol` | Downloads screenshots taken by the (new) Snipping Tool. | No independent live result retained |
| [`spider_plus`](spider_plus.md) | `native-protocol` | List files recursively and save a JSON share-file metadata to the 'OUTPUT_FOLDER'. See module options for finer configuration. | Retained evidence exists |
| [`spooler`](spooler.md) | `native-protocol` | Detect if print spooler is enabled or not | Retained evidence exists |
| [`subnets`](subnets.md) | `native-protocol` | Retrieves the different Sites and Subnets of an Active Directory | Retained evidence exists |
| [`teams_localdb`](teams_localdb.md) | `mixed` | Retrieves the cleartext ssoauthcookie from the local Microsoft Teams database, if teams is open we kill all Teams process | No independent live result retained |
| [`test_connection`](test_connection.md) | `provider-compatible` | Pings a host | Retained evidence exists |
| [`timeroast`](timeroast.md) | `native-protocol` | Timeroasting exploits Windows NTP authentication to request password hashes of any computer or trust account | No independent live result retained |
| [`uac`](uac.md) | `native-protocol` | Checks UAC status | Retained evidence exists |
| [`user-desc`](user-desc.md) | `native-protocol` | Get user descriptions stored in Active Directory | Retained evidence exists |
| [`veeam`](veeam.md) | `provider-compatible` | Extracts credentials from local Veeam SQL Database | No independent live result retained |
| [`vnc`](vnc.md) | `native-protocol` | Loot Passwords from VNC server and client configurations | No independent live result retained |
| [`wam`](wam.md) | `native-protocol` | Dump access token from Token Broker Cache. More info here https://blog.xpnsec.com/wam-bam/. Module by zblurx | No independent live result retained |
| [`wcc`](wcc.md) | `native-protocol` | Check various security configuration items on Windows machines | Retained evidence exists |
| [`wdigest`](wdigest.md) | `native-protocol` | Creates/Deletes the 'UseLogonCredential' registry key enabling WDigest cred dumping on Windows >= 8.1 | No independent live result retained |
| [`web_delivery`](web_delivery.md) | `provider-compatible` | Kicks off a Metasploit Payload using the exploit/multi/script/web_delivery module | No independent live result retained |
| [`webdav`](webdav.md) | `native-protocol` | Checks whether the WebClient service is running on the target | Retained evidence exists |
| [`whoami`](whoami.md) | `native-protocol` | Get details of provided user | Retained evidence exists |
| [`wifi`](wifi.md) | `native-protocol` | Get key of all wireless interfaces | No independent live result retained |
| [`winscp`](winscp.md) | `native-protocol` | Looks for WinSCP.ini files in the registry and default locations and tries to extract credentials. | Retained evidence exists |
| [`zerologon`](zerologon.md) | `native-protocol` | Module to check if the DC is vulnerable to Zerologon aka CVE-2020-1472 | No independent live result retained |
