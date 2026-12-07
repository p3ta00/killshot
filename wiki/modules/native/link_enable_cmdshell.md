# link_enable_cmdshell

> **Status — Classified compatibility module:** Route: native-protocol. Retained evidence exists.

## Synopsis

Enable or disable xp_cmdshell on a linked MSSQL server

## What it does

`link_enable_cmdshell` is an installed NetExec compatibility module described by its official source as: Enable or disable xp_cmdshell on a linked MSSQL server. Its declared protocol surface is mssql, and Killshot classifies its implementation route as `native-protocol`.

## Why and when to use it

Use `link_enable_cmdshell` when that source-defined capability is the authorized objective and a stock module is preferable to recreating its protocol behavior. The `native-protocol` classification tells the operator whether Killshot can supply the connection objects and hooks the module actually uses.

## Prerequisites and permissions

Supply working mssql authentication, satisfy the product/role/OS conditions stated by the module, and configure its source-declared options (beginning with: Defines the options for enabling or disabling xp_cmdshell on the linked server.). The installed metadata reports `requires_admin=not declared`; an undeclared value is not a promise that low privilege is sufficient.

## Successful output and artifacts

Successful `link_enable_cmdshell` output is the module-specific result implied by “Enable or disable xp_cmdshell on a linked MSSQL server”, emitted through its declared hooks (`none`) and native operations (`module-defined`). Killshot does not turn a zero exit code into fabricated evidence; retained output must contain that meaningful result.

## Usage

```text
killshot mssql TARGET -u USER [-p '[REDACTED]'|-H NTLM_HASH|-k] -M link_enable_cmdshell [-o NAME=VALUE ...]
```

## Supported Protocols

mssql

## Actions

`execute`

| Property | Value |
|---|---|
| Killshot route | `native-protocol` |
| Supported protocols from installed source | `mssql` |
| Generic execution hooks | `none` |
| Native connection operations | `module-defined` |
| Requires admin | `not declared` |
| Upstream opsec-safe declaration | `not declared` |
| Installed source | `/usr/lib/python3/dist-packages/nxc/modules/link_enable_cmdshell.py` |

## Module Options

```text
Defines the options for enabling or disabling xp_cmdshell on the linked server.
ACTION           Specifies whether to enable or disable:
                  - enable (default)
                  - disable
LINKED_SERVER    The name of the linked SQL server to target.
```

## Examples

## Runnable compatibility command

```bash
killshot mssql 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M link_enable_cmdshell
```

## Evidence

- `results/goad/mssql/configured/link_enable_cmdshell-disable.log`
- `results/goad/mssql/configured/link_enable_cmdshell-enable.log`
- `results/goad/mssql/configured2/link_enable_cmdshell-disable.log`
- `results/goad/mssql/configured2/link_enable_cmdshell-enable.log`

## Routing rule

Native LDAP, SMB, MSSQL, WMI, registry, share, coercion, and connection-object operations remain on the native protocol path. Provider-compatible hooks may use Killshot's execution boundary. A mixed module retains both behaviors.

## Prerequisites and cleanup

Read the module's installed option help before execution. Product-, role-, hardware-, OS-, or vulnerability-specific prerequisites remain mandatory. Mutating modules require a reversible authorized-lab plan; a zero exit code without the module's meaningful result is not a pass.
