# Killshot Modules

Every operational module in `killshot -M help` has an individual page below.

| Module | Purpose | Status |
|---|---|---|
| [`ad-badsuccessor`](ad-badsuccessor.md) | Create an authorized dMSA successor in a delegated OU. | Built / not independently live-validated |
| [`ad-object`](ad-object.md) | Read, set, or delete selected AD object attributes through Killshot/BloodyAD. | Built / not independently live-validated |
| [`ad-profile`](ad-profile.md) | One-shot comprehensive read-only AD object profile through Killshot/BloodyAD. | Built / not independently live-validated |
| [`ad-rbcd`](ad-rbcd.md) | Add or remove an authorized RBCD delegation through Killshot/BloodyAD. | Built / not independently live-validated |
| [`ad-shadow`](ad-shadow.md) | Add a shadow credential to an authorized AD object through Killshot/BloodyAD. | Built / not independently live-validated |
| [`ad-trusts`](ad-trusts.md) | Discover and profile all trusted-domain objects in the current AD domain. | Built / not independently live-validated |
| [`ad-writable`](ad-writable.md) | Enumerate writable AD objects through Killshot/BloodyAD. | Built / not independently live-validated |
| [`adcs-auth`](adcs-auth.md) | Authenticate an AD CS PFX through Killshot/Certipy. | Built / not independently live-validated |
| [`adcs-request`](adcs-request.md) | Request an AD CS certificate through Killshot/Certipy. | Built / not independently live-validated |
| [`adcs-template`](adcs-template.md) | Back up, configure, or restore an AD CS template through Killshot/Certipy. | Built / not independently live-validated |
| [`adsearch`](adsearch.md) | Targeted LDAP queries (faster than SharpHound for single lookups) | Environment-blocked |
| [`badpotato`](badpotato.md) | Named pipe SeImpersonate → SYSTEM | Win10, Server 2016-2019 (requires SeImpersonatePrivilege) | Environment-blocked |
| [`bloodhound-collect`](bloodhound-collect.md) | Collect AD graph data client-side through Killshot/BloodHound.py. | Built / not independently live-validated |
| [`canary`](canary.md) | Benign transfer/execution canary with a unique verification token. | Built / not independently live-validated |
| [`certify`](certify.md) | AD CS enumeration | Environment-blocked |
| [`chisel`](chisel.md) | Chisel tunneling client (native PE) | Built / not independently live-validated |
| [`command`](command.md) | Killshot runner-backed command execution with stdout/stderr capture | Live-validated |
| [`efspotato`](efspotato.md) | EFS RPC → SYSTEM | Win10, Server 2016-2019 (requires SeImpersonatePrivilege) | Environment-blocked |
| [`godpotato`](godpotato.md) | SeImpersonate→SYSTEM via RPC | Win10/11, Server 2012-2022 (requires SeImpersonatePrivilege) | Live-validated |
| [`inventory`](inventory.md) | Read-only host identity, OS, network, and privilege inventory. | Live-validated |
| [`juicypotatong`](juicypotatong.md) | COM hijack → SYSTEM, no BITS needed | Win10/11, Server 2019/2022 (requires SeImpersonatePrivilege) | Environment-blocked |
| [`kerberos-asrep`](kerberos-asrep.md) | Request AS-REP roast material through Killshot/Impacket. | Built / not independently live-validated |
| [`kerberos-s4u`](kerberos-s4u.md) | Request an S4U service ticket through Killshot/Impacket. | Built / not independently live-validated |
| [`krbrelayup`](krbrelayup.md) | Kerberos relay privilege escalation | Environment-blocked |
| [`lab-setup`](lab-setup.md) | Configure an intentionally vulnerable Windows credential/WinRM lab fixture (WinRM exposed to the lab network). | Built / not independently live-validated |
| [`lazagne`](lazagne.md) | Multi-browser/app credential extraction | Built / not independently live-validated |
| [`ldap-module`](ldap-module.md) | Run a named low-privilege NetExec LDAP module through Killshot. | Live-validated |
| [`ldap-users`](ldap-users.md) | Enumerate domain users through Killshot's authenticated LDAP transport. | Live-validated |
| [`ligolo-agent`](ligolo-agent.md) | Ligolo-ng tunneling agent (native PE) | Built / not independently live-validated |
| [`mimikatz`](mimikatz.md) | Credential extraction — SAM dump requires SYSTEM scheduled task | Built / not independently live-validated |
| [`mssql-query`](mssql-query.md) | Run an authorized SQL query through Killshot's authenticated MSSQL transport. | Live-validated |
| [`printnotifypotato`](printnotifypotato.md) | PrintNotify COM token impersonation | Win10/11, Server 2012-2022 (requires SeImpersonatePrivilege) | Environment-blocked |
| [`printspoofer`](printspoofer.md) | SpoolFool → SYSTEM | Win10, Server 2016-2022 (requires SeImpersonatePrivilege) | Environment-blocked |
| [`rdp-exec`](rdp-exec.md) | Launch a specified authorized command as an RDP alternate shell. | Built / not independently live-validated |
| [`rdp-shell`](rdp-shell.md) | Launch an authorized RDP alternate shell through Killshot/FreeRDP. | Built / not independently live-validated |
| [`rubeus`](rubeus.md) | Kerberos abuse toolkit | Built / not independently live-validated |
| [`runascs`](runascs.md) | Runas with creds — no interactive session needed | Built / not independently live-validated |
| [`seatbelt`](seatbelt.md) | Host survey / privesc checks | Live-validated |
| [`sharpchrome`](sharpchrome.md) | Chrome credential extraction | Built / not independently live-validated |
| [`sharpdpapi`](sharpdpapi.md) | DPAPI credential extraction | Live-validated |
| [`sharpgpoabuse`](sharpgpoabuse.md) | GPO-based lateral movement / persistence | Built / not independently live-validated |
| [`sharphound`](sharphound.md) | BloodHound collector | Environment-blocked |
| [`sharpup`](sharpup.md) | Privilege escalation checks | Live-validated |
| [`sigmapotato`](sigmapotato.md) | GodPotato-derived token impersonation with in-memory .NET support | Win8-11, Server 2012-2022 (requires SeImpersonatePrivilege or SeAssignPrimaryTokenPrivilege) | Environment-blocked |
| [`sliver`](sliver.md) | Generate/cache a Sliver mTLS implant and optionally deliver it. | Built / not independently live-validated |
| [`smb-callback-lnk`](smb-callback-lnk.md) | Upload a benign one-shot TCP callback shortcut to an authorized writable SMB share. | Built / not independently live-validated |
| [`smb-delete`](smb-delete.md) | Delete one explicitly named file from an authorized writable SMB share. | Built / not independently live-validated |
| [`smb-dir`](smb-dir.md) | List a directory in an accessible SMB share through Killshot. | Live-validated |
| [`smb-get`](smb-get.md) | Download one authorized lab file from an SMB share through Killshot. | Live-validated |
| [`smb-put`](smb-put.md) | Upload one authorized lab file to a writable SMB share through Killshot. | Built / not independently live-validated |
| [`smb-script-canary`](smb-script-canary.md) | Generate and upload a uniquely named benign HTTP callback shell-script canary. | Built / not independently live-validated |
| [`smb-sessions`](smb-sessions.md) | Enumerate visible SMB and logged-on user sessions through Killshot. | Built / not independently live-validated |
| [`smb-shares`](smb-shares.md) | Enumerate SMB shares through Killshot's authenticated NetExec transport. | Live-validated |
| [`smb-spider`](smb-spider.md) | Recursively list an accessible SMB share through Killshot. | Live-validated |
| [`smb-tasklist`](smb-tasklist.md) | Enumerate remote processes through authenticated SMB RPC. | Built / not independently live-validated |
| [`snaffler`](snaffler.md) | SMB share credential/secret file hunter | Built / not independently live-validated |
| [`sqlrecon`](sqlrecon.md) | MSSQL enumeration and command execution | Built / not independently live-validated |
| [`sweetpotato`](sweetpotato.md) | Multi-technique (EfsPotato+PrintSpoofer) → SYSTEM | Win10, Server 2016-2022 (requires SeImpersonatePrivilege) | Live-validated |
| [`whisker`](whisker.md) | Shadow Credentials attack | Built / not independently live-validated |
| [`winpeas`](winpeas.md) | Windows privilege escalation scanner | Built / not independently live-validated |
