# exec_on_link

> **Status — Classified compatibility module:** Route: native-protocol. Retained evidence exists.

## Synopsis

Execute commands on a SQL Server linked server

## What it does

`exec_on_link` is an installed NetExec compatibility module described by its official source as: Execute commands on a SQL Server linked server. Its declared protocol surface is mssql, and Killshot classifies its implementation route as `native-protocol`.

## Why and when to use it

Use `exec_on_link` when that source-defined capability is the authorized objective and a stock module is preferable to recreating its protocol behavior. The `native-protocol` classification tells the operator whether Killshot can supply the connection objects and hooks the module actually uses.

## Prerequisites and permissions

Supply working mssql authentication, satisfy the product/role/OS conditions stated by the module, and configure its source-declared options (beginning with: LINKED_SERVER: The name of the linked server to execute the command on.). The installed metadata reports `requires_admin=not declared`; an undeclared value is not a promise that low privilege is sufficient.

## Successful output and artifacts

Successful `exec_on_link` output is the module-specific result implied by “Execute commands on a SQL Server linked server”, emitted through its declared hooks (`none`) and native operations (`module-defined`). Killshot does not turn a zero exit code into fabricated evidence; retained output must contain that meaningful result.

## Usage

```text
killshot mssql TARGET -u USER [-p '[REDACTED]'|-H NTLM_HASH|-k] -M exec_on_link [-o NAME=VALUE ...]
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
| Installed source | `/usr/lib/python3/dist-packages/nxc/modules/exec_on_link.py` |

## Module Options

```text
LINKED_SERVER: The name of the linked server to execute the command on.
COMMAND: The command to execute on the linked server.
```

## Examples

## Runnable compatibility command

```bash
killshot mssql 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M exec_on_link
```

## Evidence

- `results/goad/mssql/configured/exec_on_link.log`
- `results/goad/mssql/configured2/exec_on_link.log`
- `results/goad/mssql/linked-final/3-exec_on_link.log`

## Routing rule

Native LDAP, SMB, MSSQL, WMI, registry, share, coercion, and connection-object operations remain on the native protocol path. Provider-compatible hooks may use Killshot's execution boundary. A mixed module retains both behaviors.

## Prerequisites and cleanup

Read the module's installed option help before execution. Product-, role-, hardware-, OS-, or vulnerability-specific prerequisites remain mandatory. Mutating modules require a reversible authorized-lab plan; a zero exit code without the module's meaningful result is not a pass.
