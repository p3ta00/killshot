# Killshot GOAD validation report

Date: 2026-11-21

## Scope

Authorized five-host GOAD lab:

| Host | Address | Role |
|---|---|---|
| KINGSLANDING / GOAD-DC01 | 192.168.56.10 | sevenkingdoms.local DC |
| WINTERFELL / GOAD-DC02 | 192.168.56.11 | north.sevenkingdoms.local DC |
| MEEREEN / GOAD-DC03 | 192.168.56.12 | essos.local DC |
| CASTELBLACK / GOAD-SRV02 | 192.168.56.22 | member server |
| BRAAVOS / GOAD-SRV03 | 192.168.56.23 | member server |

All testing originated from Kali WSL. No route, DNS, interface, VPN, firewall, or tunnel changes were made to the separate Kali VM.

## Results

### Automated tests

The isolated project environment `.venv` was created from `requirements-ops.txt`.

```text
154 passed, 5 subtests passed
```

### Authentication and services

Administrative SMB authentication succeeded on all five hosts. The three DCs exposed DNS, Kerberos, LDAP/LDAPS, SMB, RDP, WinRM, and Global Catalog services. Both member servers exposed SMB, RDP, and WinRM.

### Killshot runner-backed command execution

Both command modes were exercised on every host:

- `-x`: `whoami` plus `dir C:\Windows\Temp`
- `-X`: PowerShell marker plus `Get-ChildItem C:\Windows\Temp`

```text
10 passed, 0 failed, 0 timed out
```

Evidence: `results/goad/runner-summary.json` and `results/goad/runner/*.log`.

This validated authentication, upload, remote execution, output-file creation, SMB download, stdout presentation, and cleanup. Killshot was changed to use `--no-output` for NXC's launcher command because four hosts executed WMI commands but NXC could not retrieve its own transient output file. Killshot's dedicated result file is now the authoritative output channel.

### NXC module coverage

All 125 installed NXC modules were parsed and classified:

```text
live eligible: 16
capability/policy skip: 48
default-deny live execution: 61
```

The live matrix ran 62 host/module combinations. Initial results were 40 pass, 18 fail, and 4 timeout. Every actionable harness issue was then resolved:

- `find-computer`: supplied `TEXT=server`; passed on all three DCs.
- `groupmembership`: supplied `USER=administrator`; passed on all three DCs.
- `spider_plus`: bounded the share filters; passed on CASTELBLACK.

Corrected rerun:

```text
7 passed, 0 failed, 0 timed out
```

Remaining non-passing initial records are environmental or lifecycle facts, not Killshot regressions:

- `badsuccessor`: requires Windows Server 2025; all GOAD DCs are Server 2016/2019.
- `pso`: removed NXC module; functionality moved to NXC core `--pso`.
- `sccm-recon6`: SCCM registry/product state is absent.
- Unbounded `spider_plus` runs were intentionally replaced by one bounded validation run; four exceeded 120 seconds and BRAAVOS encountered malformed UTF-16 metadata during the unbounded pass.

Evidence:

- `results/goad/validation-plan.json`
- `results/goad/live-summary.json`
- `results/goad/live/*.log`
- `results/goad/corrected/summary.json`
- `results/goad/corrected/*.log`

### ADCS

ADCS already exists; no installation or lab mutation was required.

- KINGSLANDING: ADCS and HTTP web enrollment detected; ESC8 reported.
- BRAAVOS: ADCS and HTTP web enrollment detected; ESC8 reported.

Evidence: `results/goad/live/dc01-smb-enum_ca.log` and `results/goad/live/srv03-smb-enum_ca.log`.

## Coverage boundaries

The 61 default-deny modules were statically validated but not live-fired. They include credential dumping, persistence, coercion, exploitation, process injection, security-control changes, and destructive operations. Full module discovery, syntax, options, routing, and capability records remain in the validation plan.

The existing lab cannot validate Server 2025-only `badsuccessor` without adding a separate Server 2025 DC. SCCM-specific validation requires a real SCCM site; a registry-only mock would not provide honest protocol compatibility.

## Secrets and cleanup

- Credentials are absent from repository files and captured evidence.
- Evidence logs replace passwords with `********`.
- Temporary credential files under `/tmp/.goad-*-pass` were removed after testing.
- No Kali VM route or VPN state was changed.
