# Privilege-Escalation Enumeration

Killshot has three distinct privilege-enumeration paths. They are not interchangeable.

| Module | Purpose | Status |
|---|---|---|
| `sharpup` | Fast checks for modifiable services, paths, autoruns, scheduled tasks, token privileges, and policy issues | Live-validated on Windows 11 24H2; the tested identity was already high integrity |
| `seatbelt` | Broad host-security survey across many check groups | Live-validated: Seatbelt 1.2.2 launched and collected output |
| `winpeas` | Deep local enumeration with extensive output | Built; historic Windows execution exists, but large-output transport should be revalidated per target |

**Command**

```bash
killshot winrm TARGET -u USER -p '[REDACTED]' -M sharpup execute
```

**Observed result**

```text
=== SharpUp: Running Privilege Escalation Checks ===
[*] Already in high integrity, no need to privesc!
[*] Completed Privesc Checks in 0 seconds
```
**Command**

```bash
killshot winrm TARGET -u USER -p '[REDACTED]' -M seatbelt execute --set group=all
```

**Observed result**

```text
Seatbelt v1.2.2
[*] Running system checks...
[*] Completed collection
```

Do not interpret “already high integrity” as a discovered escalation path. It means the test account was already elevated.
