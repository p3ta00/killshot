# Built-in Module Catalog

| Module | Purpose | Actions |
|---|---|---|
| [`inventory`](killshot/inventory.md) | Read-only host identity, OS, network, and privilege inventory. | execute |
| [`smb-shares`](killshot/smb-shares.md) | Enumerate SMB shares through Killshot's authenticated NetExec transport. | execute |
| [`smb-sessions`](killshot/smb-sessions.md) | Enumerate visible SMB and logged-on user sessions through Killshot. | execute |
| [`smb-spider`](killshot/smb-spider.md) | Recursively list an accessible SMB share through Killshot. | execute |
| [`smb-dir`](killshot/smb-dir.md) | List a directory in an accessible SMB share through Killshot. | execute |
| [`smb-get`](killshot/smb-get.md) | Download one authorized lab file from an SMB share through Killshot. | execute |
| [`smb-script-canary`](killshot/smb-script-canary.md) | Generate and upload a uniquely named benign HTTP callback shell-script canary. | execute |
| [`smb-callback-lnk`](killshot/smb-callback-lnk.md) | Upload a benign one-shot TCP callback shortcut to an authorized writable SMB share. | execute |
| [`smb-put`](killshot/smb-put.md) | Upload one authorized lab file to a writable SMB share through Killshot. | execute |
| [`smb-delete`](killshot/smb-delete.md) | Delete one explicitly named file from an authorized writable SMB share. | execute |
| [`rdp-shell`](killshot/rdp-shell.md) | Launch an authorized RDP alternate shell through Killshot/FreeRDP. | execute |
| [`rdp-exec`](killshot/rdp-exec.md) | Launch a specified authorized command as an RDP alternate shell. | execute |
| [`ldap-users`](killshot/ldap-users.md) | Enumerate domain users through Killshot's authenticated LDAP transport. | execute |
| [`ldap-module`](killshot/ldap-module.md) | Run a named low-privilege NetExec LDAP module through Killshot. | execute |
| [`bloodhound-collect`](killshot/bloodhound-collect.md) | Collect AD graph data client-side through Killshot/BloodHound.py. | execute |
| [`ad-writable`](killshot/ad-writable.md) | Enumerate writable AD objects through Killshot/BloodyAD. | execute |
| [`ad-profile`](killshot/ad-profile.md) | One-shot comprehensive read-only AD object profile through Killshot/BloodyAD. | execute |
| [`ad-trusts`](killshot/ad-trusts.md) | Discover and profile all trusted-domain objects in the current AD domain. | execute |
| [`ad-object`](killshot/ad-object.md) | Read, set, or delete selected AD object attributes through Killshot/BloodyAD. | execute |
| [`ad-rbcd`](killshot/ad-rbcd.md) | Add or remove an authorized RBCD delegation through Killshot/BloodyAD. | execute |
| [`ad-shadow`](killshot/ad-shadow.md) | Add a shadow credential to an authorized AD object through Killshot/BloodyAD. | execute |
| [`ad-badsuccessor`](killshot/ad-badsuccessor.md) | Create an authorized dMSA successor in a delegated OU. | execute |
| [`kerberos-s4u`](killshot/kerberos-s4u.md) | Request an S4U service ticket through Killshot/Impacket. | execute |
| [`kerberos-asrep`](killshot/kerberos-asrep.md) | Request AS-REP roast material through Killshot/Impacket. | execute |
| [`smb-tasklist`](killshot/smb-tasklist.md) | Enumerate remote processes through authenticated SMB RPC. | execute |
| [`mssql-query`](killshot/mssql-query.md) | Run an authorized SQL query through Killshot's authenticated MSSQL transport. | execute |
| [`adcs-request`](killshot/adcs-request.md) | Request an AD CS certificate through Killshot/Certipy. | execute |
| [`adcs-auth`](killshot/adcs-auth.md) | Authenticate an AD CS PFX through Killshot/Certipy. | execute |
| [`adcs-template`](killshot/adcs-template.md) | Back up, configure, or restore an AD CS template through Killshot/Certipy. | execute |
| [`canary`](killshot/canary.md) | Benign transfer/execution canary with a unique verification token. | generate, execute |
| [`sliver`](killshot/sliver.md) | Generate/cache a Sliver mTLS implant and optionally deliver it. | generate, execute |
| [`lab-setup`](killshot/lab-setup.md) | Configure an intentionally vulnerable Windows credential/WinRM lab fixture (WinRM exposed to the lab network). | execute |
