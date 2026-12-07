# Potato Privilege Escalation

Potato modules are sensitive. Killshot requires an explicit `--confirm-sensitive MODULE` and a target identity with the required token privilege. A process launch alone is not proof of SYSTEM; output must contain the module's success marker and `NT AUTHORITY\SYSTEM`, or another explicit completion artifact.

| Module | Technique / platform note | Required privilege | Validation |
|---|---|---|---|
| `sigmapotato` | GodPotato-derived token impersonation with in-memory .NET support | Win8-11, Server 2012-2022 | SeImpersonatePrivilege or SeAssignPrimaryTokenPrivilege | Built; requires a fresh target with SeImpersonatePrivilege for live validation |
| `printnotifypotato` | PrintNotify COM token impersonation | Win10/11, Server 2012-2022 | SeImpersonatePrivilege | Environment-blocked: no usable token captured |
| `godpotato` | SeImpersonate→SYSTEM via RPC | Win10/11, Server 2012-2022 | SeImpersonatePrivilege | Live-validated: produced NT AUTHORITY\SYSTEM on Windows 11 24H2 |
| `printspoofer` | SpoolFool → SYSTEM | Win10, Server 2016-2022 | SeImpersonatePrivilege | Environment-blocked on the test VM: spooler path unavailable |
| `juicypotatong` | COM hijack → SYSTEM, no BITS needed | Win10/11, Server 2019/2022 | SeImpersonatePrivilege | Environment-blocked: viable COM activation path not present |
| `sweetpotato` | Multi-technique (EfsPotato+PrintSpoofer) → SYSTEM | Win10, Server 2016-2022 | SeImpersonatePrivilege | Live-validated: SYSTEM and command output confirmed through the synchronized runner |
| `badpotato` | Named pipe SeImpersonate → SYSTEM | Win10, Server 2016-2019 | SeImpersonatePrivilege | Environment-blocked: RpcOpenPrinter trigger failed |
| `efspotato` | EFS RPC → SYSTEM | Win10, Server 2016-2019 | SeImpersonatePrivilege | Environment-blocked: EFS RPC trigger rejected/timed out |

**Command**

```bash
killshot winrm TARGET -u SERVICE -p '[REDACTED]' -M godpotato execute --set command='cmd /c whoami' --confirm-sensitive godpotato
```

**Observed result**

```text
[*] Pipe Connected!
[*] CurrentUser: NT AUTHORITY\NETWORK SERVICE
[*] Find System Token : True
[*] CurrentUser: NT AUTHORITY\SYSTEM
[*] process start with pid [PID]
nt authority\system
```

## Safety and cleanup

Use `whoami` as the validation command. Do not add users, disable security controls, or persist access merely to prove escalation. Result files are downloaded and remote temporary artifacts are removed.

## Legacy generator-only potato

`RemotePotato0` is recognized by `gen_potato.py`, but it is absent from the operational module catalog, JSON schema, help, validation order, and automated module coverage. It is therefore **stranded / not operationally supported**, not a ninth working `-M` module.
