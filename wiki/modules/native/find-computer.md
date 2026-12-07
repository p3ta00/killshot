# find-computer

> **Status — Classified compatibility module:** Route: native-protocol. Retained evidence exists.

## Synopsis

Finds computers in the domain via the provided text

## What it does

`find-computer` is an installed NetExec compatibility module described by its official source as: Finds computers in the domain via the provided text. Its declared protocol surface is ldap, and Killshot classifies its implementation route as `native-protocol`.

## Why and when to use it

Use `find-computer` when that source-defined capability is the authorized objective and a stock module is preferable to recreating its protocol behavior. The `native-protocol` classification tells the operator whether Killshot can supply the connection objects and hooks the module actually uses.

## Prerequisites and permissions

Supply working ldap authentication, satisfy the product/role/OS conditions stated by the module, and configure its source-declared options (beginning with: TEXT    Search TEXT in the operating system or name of the computer.). The installed metadata reports `requires_admin=not declared`; an undeclared value is not a promise that low privilege is sufficient.

## Successful output and artifacts

Successful `find-computer` output is the module-specific result implied by “Finds computers in the domain via the provided text”, emitted through its declared hooks (`none`) and native operations (`resolver`). Killshot does not turn a zero exit code into fabricated evidence; retained output must contain that meaningful result.

## Usage

```text
killshot ldap TARGET -u USER [-p '[REDACTED]'|-H NTLM_HASH|-k] -M find-computer [-o NAME=VALUE ...]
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
| Native connection operations | `resolver` |
| Requires admin | `not declared` |
| Upstream opsec-safe declaration | `not declared` |
| Installed source | `/usr/lib/python3/dist-packages/nxc/modules/find-computer.py` |

## Module Options

```text
TEXT    Search TEXT in the operating system or name of the computer.

Examples:
nxc ldap $DC-IP -u Username -p '[REDACTED]'word -M find-computer -o TEXT="server"
nxc ldap $DC-IP -u Username -p '[REDACTED]'word -M find-computer -o TEXT="SQL"
```

## Examples

## Not runnable through Killshot

No command is shown because the protocol/module is unavailable through the current parser; syntax is not invented.

- Killshot CLI does not accept installed source protocol(s): ldap
- No corresponding official wiki page/content match found
- Source direct option access does not by itself establish requiredness: TEXT

## Evidence

- `results/goad/corrected/dc01-find-computer.log`
- `results/goad/corrected/dc02-find-computer.log`
- `results/goad/corrected/dc03-find-computer.log`
- `results/goad/live/dc01-ldap-find-computer.log`

## Routing rule

Native LDAP, SMB, MSSQL, WMI, registry, share, coercion, and connection-object operations remain on the native protocol path. Provider-compatible hooks may use Killshot's execution boundary. A mixed module retains both behaviors.

## Prerequisites and cleanup

Read the module's installed option help before execution. Product-, role-, hardware-, OS-, or vulnerability-specific prerequisites remain mandatory. Mutating modules require a reversible authorized-lab plan; a zero exit code without the module's meaningful result is not a pass.
