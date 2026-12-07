# impersonate

> **Status — Classified compatibility module:** Route: provider-compatible. Retained evidence exists.

## Synopsis

List and impersonate tokens to run command as locally logged on users

## What it does

`impersonate` is an installed NetExec compatibility module described by its official source as: List and impersonate tokens to run command as locally logged on users. Its declared protocol surface is smb, and Killshot classifies its implementation route as `provider-compatible`.

## Why and when to use it

Use `impersonate` when that source-defined capability is the authorized objective and a stock module is preferable to recreating its protocol behavior. The `provider-compatible` classification tells the operator whether Killshot can supply the connection objects and hooks the module actually uses.

## Prerequisites and permissions

Supply working smb authentication, satisfy the product/role/OS conditions stated by the module, and configure its source-declared options (beginning with: TOKEN     // Token id to usurp). The installed metadata reports `requires_admin=not declared`; an undeclared value is not a promise that low privilege is sufficient.

## Successful output and artifacts

Successful `impersonate` output is the module-specific result implied by “List and impersonate tokens to run command as locally logged on users”, emitted through its declared hooks (`execute`) and native operations (`module-defined`). Killshot does not turn a zero exit code into fabricated evidence; retained output must contain that meaningful result.

## Usage

```text
killshot smb TARGET -u USER [-p '[REDACTED]'|-H NTLM_HASH|-k] -M impersonate [-o NAME=VALUE ...]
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
| Installed source | `/usr/lib/python3/dist-packages/nxc/modules/impersonate.py` |

## Module Options

```text
TOKEN     // Token id to usurp
EXEC      // Command to exec
IMP_EXE   // Path to the Impersonate binary on your local computer
```

## Enumerate before running

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-shares execute
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M inventory execute
```

Module check: correlate `impersonate` prerequisites with its documented target, privilege, service, and artifact requirements.

**Positive evidence:** OS/build, current user context, service availability, and an authorized execution route are established. Positive output must identify the intended target and authorized identity, not merely show that port 445 responds.

**Stop conditions:** Do not run `impersonate` when its documented prerequisite evidence is absent. Also do not run when administrative execution is not authorized, service viability is unknown, or the host identity differs from scope.

## Examples

## Runnable compatibility command

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M impersonate
```

## Evidence

- `results/goad/mssql/configured2/enum_impersonate.log`
- `results/goad/mssql/srv02-enum_impersonate.log`
- `results/goad/mssql/srv03-enum_impersonate.log`

## Routing rule

Native LDAP, SMB, MSSQL, WMI, registry, share, coercion, and connection-object operations remain on the native protocol path. Provider-compatible hooks may use Killshot's execution boundary. A mixed module retains both behaviors.

## Prerequisites and cleanup

Read the module's installed option help before execution. Product-, role-, hardware-, OS-, or vulnerability-specific prerequisites remain mandatory. Mutating modules require a reversible authorized-lab plan; a zero exit code without the module's meaningful result is not a pass.
