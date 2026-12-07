# Killshot

Killshot is an operator-facing orchestration toolkit for authorized Windows and Active Directory labs. It combines its own runner, stager, evidence, cleanup, tool-module, and validation layers with NetExec-compatible authentication and protocol handling.

This is **Killshot's wiki**. It is not a renamed copy of NetExec documentation.

[Open the complete coverage dashboard](coverage.md) · [Browse all Killshot modules](modules/killshot/index.md) · [Browse all compatibility modules](modules/native/index.md)

## What Killshot adds

- Runner-backed Windows `-x` and `-X` command execution with downloaded output.
- Tool generation and staged execution for host, privilege, credential, AD, SQL, and tunneling workflows.
- Eight potato-family privilege-escalation modules with explicit confirmation gates.
- SharpUp, Seatbelt, and winPEAS privilege-enumeration workflows.
- ADSearch, SharpHound, LDAP, BloodyAD, Kerberos, AD CS, and stock-module routing.
- Ligolo and Chisel detached tunnel agents with connection verification.
- Per-target evidence files, bounded timeouts, and target-side cleanup.

## Verified baseline

| Gate | Result |
|---|---:|
| Pytest | 154 passed, 5 subtests passed |
| Unittest | 136 passed |
| GOAD runner validation | 10/10 passed: CMD and PowerShell on five hosts |
| Current target reachability | Blocked from this WSL session; no routes were changed |

**Command**

```bash
.venv/bin/python -m pytest -q
```

**Observed result**

```text
154 passed, 5 subtests passed in 7.40s
```

## Read status labels carefully

- **Built** means implementation and tests exist.
- **Live-validated** means the feature produced a meaningful result on an authorized target.
- **Environment-blocked** means the implementation ran or was inspected, but its required OS role, service, privilege, product, or network path was absent.
- **Not live-validated** means no honest execution claim is made.
