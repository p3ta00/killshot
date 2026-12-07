# Host Inventory

> **Status — Built:** The inventory module is read-only and is covered by parser/provider tests. Existing host identity evidence is live-validated through runner and protocol logs.
**Command**

```bash
killshot winrm TARGET -u USER -p '[REDACTED]' -M inventory execute
```

**Observed result**

```text
Host: TARGET
OS: Windows 11 / Windows Server
Identity: DOMAIN\USER
Architecture: x64
Privileges: [reported by target]
Network: [reported by target]
```

The bracketed fields above describe the output schema, not a fabricated target result. Run the command against the intended authorized host to populate them.
