# reg-query

> **Status — Classified compatibility module:** Route: native-protocol. Retained evidence exists.

## Synopsis

Performs a registry query on the machine

## What it does

`reg-query` is an installed NetExec compatibility module described by its official source as: Performs a registry query on the machine. Its declared protocol surface is smb, and Killshot classifies its implementation route as `native-protocol`.

## Why and when to use it

Use `reg-query` when that source-defined capability is the authorized objective and a stock module is preferable to recreating its protocol behavior. The `native-protocol` classification tells the operator whether Killshot can supply the connection objects and hooks the module actually uses.

## Prerequisites and permissions

Supply working smb authentication, satisfy the product/role/OS conditions stated by the module, and configure its source-declared options (beginning with: PATH    Registry key path to query). The installed metadata reports `requires_admin=not declared`; an undeclared value is not a promise that low privilege is sufficient.

## Successful output and artifacts

Successful `reg-query` output is the module-specific result implied by “Performs a registry query on the machine”, emitted through its declared hooks (`none`) and native operations (`module-defined`). Killshot does not turn a zero exit code into fabricated evidence; retained output must contain that meaningful result.

## Usage

```text
killshot smb TARGET -u USER [-p '[REDACTED]'|-H NTLM_HASH|-k] -M reg-query [-o NAME=VALUE ...]
```

## Supported Protocols

smb

## Actions

`execute`

| Property | Value |
|---|---|
| Killshot route | `native-protocol` |
| Supported protocols from installed source | `smb` |
| Generic execution hooks | `none` |
| Native connection operations | `module-defined` |
| Requires admin | `not declared` |
| Upstream opsec-safe declaration | `not declared` |
| Installed source | `/usr/lib/python3/dist-packages/nxc/modules/reg-query.py` |

## Module Options

```text
PATH    Registry key path to query
KEY     Registry key value to retrieve
VALUE   Registry key value to set (only used for modification)
        Will add a new registry key if the registry key does not already exist
TYPE    Type of registry to modify, add or delete. Default type : REG_SZ.
        Type supported: REG_NONE, REG_SZ, REG_EXPAND_SZ,REG_BINARY, REG_DWORD, REG_DWORD_BIG_ENDIAN, REG_LINK, REG_MULTI_SZ, REG_QWORD
DELETE  If set to True, delete a registry key if it does exist
```

## Enumerate before running

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-shares execute
```

Module check: correlate `reg-query` prerequisites with its documented target, privilege, service, and artifact requirements.

**Positive evidence:** authenticated SMB reachability and the specific inventory surface returned data. Positive output must identify the intended target and authorized identity, not merely show that port 445 responds.

**Stop conditions:** Do not run `reg-query` when its documented prerequisite evidence is absent. Also do not run when authentication fails, the requested inventory source is unavailable, or discovery would exceed scope.

## Examples

## Runnable compatibility command

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M reg-query
```

## Evidence

- `results/goad/overlay-modules/reg-query.log`

## Routing rule

Native LDAP, SMB, MSSQL, WMI, registry, share, coercion, and connection-object operations remain on the native protocol path. Provider-compatible hooks may use Killshot's execution boundary. A mixed module retains both behaviors.

## Prerequisites and cleanup

Read the module's installed option help before execution. Product-, role-, hardware-, OS-, or vulnerability-specific prerequisites remain mandatory. Mutating modules require a reversible authorized-lab plan; a zero exit code without the module's meaningful result is not a pass.
