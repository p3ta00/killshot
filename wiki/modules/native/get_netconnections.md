# get_netconnections

> **Status — Classified compatibility module:** Route: native-protocol. Retained evidence exists.

## Synopsis

Uses WMI to query network connections.

## What it does

`get_netconnections` is an installed NetExec compatibility module described by its official source as: Uses WMI to query network connections. Its declared protocol surface is smb, wmi, and Killshot classifies its implementation route as `native-protocol`.

## Why and when to use it

Use `get_netconnections` when that source-defined capability is the authorized objective and a stock module is preferable to recreating its protocol behavior. The `native-protocol` classification tells the operator whether Killshot can supply the connection objects and hooks the module actually uses.

## Prerequisites and permissions

Supply working smb, wmi authentication, satisfy the product/role/OS conditions stated by the module, and configure its source-declared options (beginning with: No options available). The installed metadata reports `requires_admin=not declared`; an undeclared value is not a promise that low privilege is sufficient.

## Successful output and artifacts

Successful `get_netconnections` output is the module-specific result implied by “Uses WMI to query network connections”, emitted through its declared hooks (`none`) and native operations (`wmi_query`). Killshot does not turn a zero exit code into fabricated evidence; retained output must contain that meaningful result.

## Usage

```text
killshot smb TARGET -u USER [-p '[REDACTED]'|-H NTLM_HASH|-k] -M get_netconnections [-o NAME=VALUE ...]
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
| Native connection operations | `wmi_query` |
| Requires admin | `not declared` |
| Upstream opsec-safe declaration | `not declared` |
| Installed source | `/usr/lib/python3/dist-packages/nxc/modules/get_netconnections.py` |

## Module Options

```text
No options available
```

## Enumerate before running

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-shares execute
```

Module check: correlate `get_netconnections` prerequisites with its documented target, privilege, service, and artifact requirements.

**Positive evidence:** authenticated SMB reachability and the specific inventory surface returned data. Positive output must identify the intended target and authorized identity, not merely show that port 445 responds.

**Stop conditions:** Do not run `get_netconnections` when its documented prerequisite evidence is absent. Also do not run when authentication fails, the requested inventory source is unavailable, or discovery would exceed scope.

## Examples

## Runnable compatibility command

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M get_netconnections
```

## Evidence

- `results/goad/tier1/srv02-get_netconnections.log`

## Routing rule

Native LDAP, SMB, MSSQL, WMI, registry, share, coercion, and connection-object operations remain on the native protocol path. Provider-compatible hooks may use Killshot's execution boundary. A mixed module retains both behaviors.

## Prerequisites and cleanup

Read the module's installed option help before execution. Product-, role-, hardware-, OS-, or vulnerability-specific prerequisites remain mandatory. Mutating modules require a reversible authorized-lab plan; a zero exit code without the module's meaningful result is not a pass.
