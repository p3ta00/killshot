# ntds-dump-raw

> **Status — Classified compatibility module:** Route: native-protocol. No independent live result retained.

## Synopsis

Extracting the ntds.dit, SAM, and SYSTEM files from DC by accessing the raw hard drive.

## What it does

`ntds-dump-raw` is an installed NetExec compatibility module described by its official source as: Extracting the ntds.dit, SAM, and SYSTEM files from DC by accessing the raw hard drive. Its declared protocol surface is smb, wmi, winrm, and Killshot classifies its implementation route as `native-protocol`.

## Why and when to use it

Use `ntds-dump-raw` when that source-defined capability is the authorized objective and a stock module is preferable to recreating its protocol behavior. The `native-protocol` classification tells the operator whether Killshot can supply the connection objects and hooks the module actually uses.

## Prerequisites and permissions

Supply working smb, wmi, winrm authentication, satisfy the product/role/OS conditions stated by the module, and configure its source-declared options (beginning with: TARGET: Specify the source from which the hashes will be extracted [NTDS, SAM, LSA] or any combination of them). The installed metadata reports `requires_admin=not declared`; an undeclared value is not a promise that low privilege is sufficient.

## Successful output and artifacts

Successful `ntds-dump-raw` output is the module-specific result implied by “Extracting the ntds.dit, SAM, and SYSTEM files from DC by accessing the raw hard drive”, emitted through its declared hooks (`none`) and native operations (`module-defined`). Killshot does not turn a zero exit code into fabricated evidence; retained output must contain that meaningful result.

## Usage

```text
killshot smb TARGET -u USER [-p '[REDACTED]'|-H NTLM_HASH|-k] -M ntds-dump-raw [-o NAME=VALUE ...]
```

## Supported Protocols

smb, wmi, winrm

## Actions

`execute`

| Property | Value |
|---|---|
| Killshot route | `native-protocol` |
| Supported protocols from installed source | `smb, wmi, winrm` |
| Generic execution hooks | `none` |
| Native connection operations | `module-defined` |
| Requires admin | `not declared` |
| Upstream opsec-safe declaration | `not declared` |
| Installed source | `/usr/lib/python3/dist-packages/nxc/modules/ntds-dump-raw.py` |

## Module Options

```text
TARGET: Specify the source from which the hashes will be extracted [NTDS, SAM, LSA] or any combination of them
Usage: nxc smb $IP -u Username -p '[REDACTED]'word -M ntds-dump-raw -o TARGET=SAM
       nxc smb $IP -u Username -p '[REDACTED]'word -M ntds-dump-raw -o TARGET=NTDS,LSA,SAM
$IP can be a Domain Controller or a regular Windows machine.
```

## Enumerate before running

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-shares execute
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-sessions execute
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M inventory execute
```

Module check: correlate `ntds-dump-raw` prerequisites with its documented target, privilege, service, and artifact requirements.

**Positive evidence:** current user context, privilege level, target process or credential store, and authorized collection scope are established. Positive output must identify the intended target and authorized identity, not merely show that port 445 responds.

**Stop conditions:** Do not run `ntds-dump-raw` when its documented prerequisite evidence is absent. Also do not run when required privilege or process is absent, protections block safe collection, or credential access is not explicitly authorized.

## Examples

## Runnable compatibility command

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M ntds-dump-raw
```

```bash
killshot winrm 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M ntds-dump-raw
```

## Evidence

- No module-named retained evidence file was found.

## Routing rule

Native LDAP, SMB, MSSQL, WMI, registry, share, coercion, and connection-object operations remain on the native protocol path. Provider-compatible hooks may use Killshot's execution boundary. A mixed module retains both behaviors.

## Prerequisites and cleanup

Read the module's installed option help before execution. Product-, role-, hardware-, OS-, or vulnerability-specific prerequisites remain mandatory. Mutating modules require a reversible authorized-lab plan; a zero exit code without the module's meaningful result is not a pass.
