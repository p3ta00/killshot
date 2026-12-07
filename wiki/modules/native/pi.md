# pi

> **Status — Classified compatibility module:** Route: provider-compatible. Retained evidence exists.

## Synopsis

Run command as logged on users via Process Injection

## What it does

`pi` is an installed NetExec compatibility module described by its official source as: Run command as logged on users via Process Injection. Its declared protocol surface is smb, and Killshot classifies its implementation route as `provider-compatible`.

## Why and when to use it

Use `pi` when that source-defined capability is the authorized objective and a stock module is preferable to recreating its protocol behavior. The `provider-compatible` classification tells the operator whether Killshot can supply the connection objects and hooks the module actually uses.

## Prerequisites and permissions

Supply working smb authentication, satisfy the product/role/OS conditions stated by the module, and configure its source-declared options (beginning with: PID       // Process ID for Target User, PID=pid). The installed metadata reports `requires_admin=not declared`; an undeclared value is not a promise that low privilege is sufficient.

## Successful output and artifacts

Successful `pi` output is the module-specific result implied by “Run command as logged on users via Process Injection”, emitted through its declared hooks (`execute`) and native operations (`module-defined`). Killshot does not turn a zero exit code into fabricated evidence; retained output must contain that meaningful result.

## Usage

```text
killshot smb TARGET -u USER [-p '[REDACTED]'|-H NTLM_HASH|-k] -M pi [-o NAME=VALUE ...]
```

## Supported Protocols

smb

## Actions

`execute`

| Property | Value |
|---|---|
| Killshot route | `provider-compatible` |
| Supported protocols from installed source | `smb` |
| Generic execution hooks | `execute` |
| Native connection operations | `module-defined` |
| Requires admin | `not declared` |
| Upstream opsec-safe declaration | `not declared` |
| Installed source | `/usr/lib/python3/dist-packages/nxc/modules/pi.py` |

## Module Options

```text
PID       // Process ID for Target User, PID=pid
EXEC      // Command to exec, EXEC='command'  Single quote is better to use

This module reads the executed command output under the name C:\windows\temp\output.txt and deletes it. In case of a possible error, it may need to be deleted manually.
```

## Enumerate before running

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-shares execute
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-sessions execute
```

Module check: correlate `pi` prerequisites with its documented target, privilege, service, and artifact requirements.

**Positive evidence:** domain identity, directory reachability, and the exact account or AD object permission are confirmed. Positive output must identify the intended target and authorized identity, not merely show that port 445 responds.

**Stop conditions:** Do not run `pi` when its documented prerequisite evidence is absent. Also do not run when the domain context is absent, object rights are unverified, or the mutation lacks explicit authorization.

## Examples

## Runnable compatibility command

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M pi
```

## Evidence

- `results/goad/corrected/srv02-spider_plus.log`
- `results/goad/live/dc01-smb-spider_plus.log`
- `results/goad/live/dc02-smb-spider_plus.log`
- `results/goad/live/dc03-smb-spider_plus.log`

## Routing rule

Native LDAP, SMB, MSSQL, WMI, registry, share, coercion, and connection-object operations remain on the native protocol path. Provider-compatible hooks may use Killshot's execution boundary. A mixed module retains both behaviors.

## Prerequisites and cleanup

Read the module's installed option help before execution. Product-, role-, hardware-, OS-, or vulnerability-specific prerequisites remain mandatory. Mutating modules require a reversible authorized-lab plan; a zero exit code without the module's meaningful result is not a pass.
