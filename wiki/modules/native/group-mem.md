# group-mem

> **Status — Classified compatibility module:** Route: native-protocol. No independent live result retained.

## Synopsis

[REMOVED] Retrieves all the members within a Group

## What it does

`group-mem` is an installed NetExec compatibility module described by its official source as: [REMOVED] Retrieves all the members within a Group. Its declared protocol surface is ldap, and Killshot classifies its implementation route as `native-protocol`.

## Why and when to use it

Use `group-mem` when that source-defined capability is the authorized objective and a stock module is preferable to recreating its protocol behavior. The `native-protocol` classification tells the operator whether Killshot can supply the connection objects and hooks the module actually uses.

## Prerequisites and permissions

Supply working ldap authentication, satisfy the product/role/OS conditions stated by the module, and configure its source-declared options (beginning with: [REMOVED] Use the ldap flag '--groups "Administrators"' instead of the module group-mem.). The installed metadata reports `requires_admin=not declared`; an undeclared value is not a promise that low privilege is sufficient.

## Successful output and artifacts

Successful `group-mem` output is the module-specific result implied by “[REMOVED] Retrieves all the members within a Group”, emitted through its declared hooks (`none`) and native operations (`sid_to_str`). Killshot does not turn a zero exit code into fabricated evidence; retained output must contain that meaningful result.

## Usage

```text
killshot ldap TARGET -u USER [-p '[REDACTED]'|-H NTLM_HASH|-k] -M group-mem [-o NAME=VALUE ...]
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
| Native connection operations | `sid_to_str` |
| Requires admin | `not declared` |
| Upstream opsec-safe declaration | `not declared` |
| Installed source | `/usr/lib/python3/dist-packages/nxc/modules/group-mem.py` |

## Module Options

```text
[REMOVED] Use the ldap flag '--groups "Administrators"' instead of the module group-mem.

group-mem: Specify group-mem to call the module
GROUP: Specify the GROUP option to query for that group's members
Usage: nxc ldap $DC-IP -u Username -p '[REDACTED]'word -M group-mem -o GROUP="domain admins"
       nxc ldap $DC-IP -u Username -p '[REDACTED]'word -M group-mem -o GROUP="domain controllers"
```

## Examples

## Not runnable through Killshot

No command is shown because the protocol/module is unavailable through the current parser; syntax is not invented.

- Killshot CLI does not accept installed source protocol(s): ldap
- No corresponding official wiki page/content match found
- Source direct option access does not by itself establish requiredness: GROUP

## Evidence

- No module-named retained evidence file was found.

## Routing rule

Native LDAP, SMB, MSSQL, WMI, registry, share, coercion, and connection-object operations remain on the native protocol path. Provider-compatible hooks may use Killshot's execution boundary. A mixed module retains both behaviors.

## Prerequisites and cleanup

Read the module's installed option help before execution. Product-, role-, hardware-, OS-, or vulnerability-specific prerequisites remain mandatory. Mutating modules require a reversible authorized-lab plan; a zero exit code without the module's meaningful result is not a pass.
