# Tool Module Catalog

The catalog is generated from Killshot's implementation, not copied from another project's docs.

| Module | Killshot purpose | Execution behavior |
|---|---|---|
| `command` | Killshot runner-backed command execution with stdout/stderr capture | internal capture file; stdout by default |
| `rubeus` | Kerberos abuse toolkit | sensitive confirmation |
| `sharphound` | BloodHound collector | captured output |
| `certify` | AD CS enumeration | captured output |
| `seatbelt` | Host survey / privesc checks | captured output |
| `sharpdpapi` | DPAPI credential extraction | sensitive confirmation |
| `sharpup` | Privilege escalation checks | captured output |
| `sharpchrome` | Chrome credential extraction | sensitive confirmation |
| `winpeas` | Windows privilege escalation scanner | captured output |
| `whisker` | Shadow Credentials attack | sensitive confirmation |
| `krbrelayup` | Kerberos relay privilege escalation | sensitive confirmation |
| `ligolo-agent` | Ligolo-ng tunneling agent (native PE) | detached / connection check |
| `chisel` | Chisel tunneling client (native PE) | detached / connection check |
| `mimikatz` | Credential extraction — SAM dump requires SYSTEM scheduled task | sensitive confirmation, internal capture file; stdout by default |
| `lazagne` | Multi-browser/app credential extraction | sensitive confirmation |
| `runascs` | Runas with creds — no interactive session needed | sensitive confirmation |
| `snaffler` | SMB share credential/secret file hunter | sensitive confirmation |
| `sqlrecon` | MSSQL enumeration and command execution | sensitive confirmation |
| `sharpgpoabuse` | GPO-based lateral movement / persistence | sensitive confirmation |
| `adsearch` | Targeted LDAP queries (faster than SharpHound for single lookups) | captured output |

Each module supports `generate` and `execute` unless its help states otherwise. Required variables and safety gates come from `modules/tool_modules.json`.
