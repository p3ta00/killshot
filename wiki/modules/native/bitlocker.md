# bitlocker

> **Status — Classified compatibility module:** Route: native-protocol. Retained evidence exists.

## Synopsis

Enumerating BitLocker Status on target(s) If it is enabled or disabled.

## What it does

`bitlocker` is an installed NetExec compatibility module described by its official source as: Enumerating BitLocker Status on target(s) If it is enabled or disabled. Its declared protocol surface is smb, wmi, and Killshot classifies its implementation route as `native-protocol`.

## Why and when to use it

Use `bitlocker` when that source-defined capability is the authorized objective and a stock module is preferable to recreating its protocol behavior. The `native-protocol` classification tells the operator whether Killshot can supply the connection objects and hooks the module actually uses.

## Prerequisites and permissions

Supply working smb, wmi authentication, satisfy the product/role/OS conditions stated by the module, and configure its source-declared options (beginning with: USAGE:). The installed metadata reports `requires_admin=not declared`; an undeclared value is not a promise that low privilege is sufficient.

## Successful output and artifacts

Successful `bitlocker` output is the module-specific result implied by “Enumerating BitLocker Status on target(s) If it is enabled or disabled”, emitted through its declared hooks (`none`) and native operations (`module-defined`). Killshot does not turn a zero exit code into fabricated evidence; retained output must contain that meaningful result.

## Usage

```text
killshot smb TARGET -u USER [-p '[REDACTED]'|-H NTLM_HASH|-k] -M bitlocker [-o NAME=VALUE ...]
```

## Supported Protocols

smb, wmi

## Actions

`execute`

| Property | Value |
|---|---|
| Killshot route | `native-protocol` |
| Supported protocols from installed source | `smb, wmi` |
| Generic execution hooks | `none` |
| Native connection operations | `module-defined` |
| Requires admin | `not declared` |
| Upstream opsec-safe declaration | `not declared` |
| Installed source | `/usr/lib/python3/dist-packages/nxc/modules/bitlocker.py` |

## Module Options

```text
USAGE:

NetExec smb <IP> -u <username> -p '[REDACTED]' -M bitlocker
NetExec wmi <IP> -u <username> -p '[REDACTED]' -M bitlocker (Better option to use on real life.)
```

## Enumerate before running

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-shares execute
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M inventory execute
```

Module check: correlate `bitlocker` prerequisites with its documented target, privilege, service, and artifact requirements.

**Positive evidence:** OS/build, current privileges, token rights, and required service viability match the tool prerequisites. Positive output must identify the intended target and authorized identity, not merely show that port 445 responds.

**Stop conditions:** Do not run `bitlocker` when its documented prerequisite evidence is absent. Also do not run when the relevant privilege or service is absent, the OS/build is incompatible, or escalation testing is out of scope.

## Examples

## Runnable compatibility command

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M bitlocker
```

## Evidence

- `results/goad/tier1/srv02-bitlocker.log`

## Routing rule

Native LDAP, SMB, MSSQL, WMI, registry, share, coercion, and connection-object operations remain on the native protocol path. Provider-compatible hooks may use Killshot's execution boundary. A mixed module retains both behaviors.

## Prerequisites and cleanup

Read the module's installed option help before execution. Product-, role-, hardware-, OS-, or vulnerability-specific prerequisites remain mandatory. Mutating modules require a reversible authorized-lab plan; a zero exit code without the module's meaningful result is not a pass.
