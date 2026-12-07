# get-desc-users

> **Status — Classified compatibility module:** Route: native-protocol. Retained evidence exists.

## Synopsis

Get description of the users. May contain password

## What it does

`get-desc-users` is an installed NetExec compatibility module described by its official source as: Get description of the users. May contain password. Its declared protocol surface is ldap, and Killshot classifies its implementation route as `native-protocol`.

## Why and when to use it

Use `get-desc-users` when that source-defined capability is the authorized objective and a stock module is preferable to recreating its protocol behavior. The `native-protocol` classification tells the operator whether Killshot can supply the connection objects and hooks the module actually uses.

## Prerequisites and permissions

Supply working ldap authentication, satisfy the product/role/OS conditions stated by the module, and configure its source-declared options (beginning with: FILTER    Apply the FILTER (grep-like) (default: '')). The installed metadata reports `requires_admin=not declared`; an undeclared value is not a promise that low privilege is sufficient.

## Successful output and artifacts

Successful `get-desc-users` output is the module-specific result implied by “Get description of the users. May contain password”, emitted through its declared hooks (`none`) and native operations (`module-defined`). Killshot does not turn a zero exit code into fabricated evidence; retained output must contain that meaningful result.

## Usage

```text
killshot ldap TARGET -u USER [-p '[REDACTED]'|-H NTLM_HASH|-k] -M get-desc-users [-o NAME=VALUE ...]
```

## Supported Protocols

ldap

## Actions

`execute`

| Property | Value |
|---|---|
| Killshot route | `native-protocol` |
| Supported protocols from installed source | `ldap` |
| Generic execution hooks | `none` |
| Native connection operations | `module-defined` |
| Requires admin | `not declared` |
| Upstream opsec-safe declaration | `not declared` |
| Installed source | `/usr/lib/python3/dist-packages/nxc/modules/get-desc-users.py` |

## Module Options

```text
FILTER    Apply the FILTER (grep-like) (default: '')
PASSWORDPOLICY    Is the windows password policy enabled ? (default: False)
MINLENGTH    Minimum password length to match, only used if PASSWORDPOLICY is True (default: 6)
```

## Examples

## Not runnable through Killshot

No command is shown because the protocol/module is unavailable through the current parser; syntax is not invented.

- Killshot CLI does not accept installed source protocol(s): ldap
- Source direct option access does not by itself establish requiredness: FILTER, MINLENGTH

## Evidence

- `results/goad/live/dc01-ldap-get-desc-users.log`
- `results/goad/live/dc02-ldap-get-desc-users.log`
- `results/goad/live/dc03-ldap-get-desc-users.log`

## Routing rule

Native LDAP, SMB, MSSQL, WMI, registry, share, coercion, and connection-object operations remain on the native protocol path. Provider-compatible hooks may use Killshot's execution boundary. A mixed module retains both behaviors.

## Prerequisites and cleanup

Read the module's installed option help before execution. Product-, role-, hardware-, OS-, or vulnerability-specific prerequisites remain mandatory. Mutating modules require a reversible authorized-lab plan; a zero exit code without the module's meaningful result is not a pass.
