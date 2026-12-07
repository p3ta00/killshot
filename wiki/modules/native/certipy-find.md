# certipy-find

> **Status — Classified compatibility module:** Route: native-protocol. Retained evidence exists.

## Synopsis

certipy find command with options to export the result to text/csv/json. Default: Show only vulnerable templates

## What it does

`certipy-find` is an installed NetExec compatibility module described by its official source as: certipy find command with options to export the result to text/csv/json. Default: Show only vulnerable templates. Its declared protocol surface is ldap, and Killshot classifies its implementation route as `native-protocol`.

## Why and when to use it

Use `certipy-find` when that source-defined capability is the authorized objective and a stock module is preferable to recreating its protocol behavior. The `native-protocol` classification tells the operator whether Killshot can supply the connection objects and hooks the module actually uses.

## Prerequisites and permissions

Supply working ldap authentication, satisfy the product/role/OS conditions stated by the module, and configure its source-declared options (beginning with: VULN        Show only vulnerable configurations (Default: True)). The installed metadata reports `requires_admin=not declared`; an undeclared value is not a promise that low privilege is sufficient.

## Successful output and artifacts

Successful `certipy-find` output is the module-specific result implied by “certipy find command with options to export the result to text/csv/json. Default: Show only vulnerable templates”, emitted through its declared hooks (`none`) and native operations (`module-defined`). Killshot does not turn a zero exit code into fabricated evidence; retained output must contain that meaningful result.

## Usage

```text
killshot ldap TARGET -u USER [-p '[REDACTED]'|-H NTLM_HASH|-k] -M certipy-find [-o NAME=VALUE ...]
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
| Installed source | `/usr/lib/python3/dist-packages/nxc/modules/certipy-find.py` |

## Module Options

```text
VULN        Show only vulnerable configurations (Default: True)
ENABLED     Show only enabled templates

Export options:
TEXT        Export results to a plain text file
CSV         Export results to a CSV file
JSON        Export results to a JSON file
```

## Examples

## Not runnable through Killshot

No command is shown because the protocol/module is unavailable through the current parser; syntax is not invented.

- Killshot CLI does not accept installed source protocol(s): ldap
- No corresponding official wiki page/content match found
- Source direct option access does not by itself establish requiredness: CSV, ENABLED, JSON, TEXT, VULN

## Evidence

- `results/goad/tier1/dc01-certipy-find.log`

## Routing rule

Native LDAP, SMB, MSSQL, WMI, registry, share, coercion, and connection-object operations remain on the native protocol path. Provider-compatible hooks may use Killshot's execution boundary. A mixed module retains both behaviors.

## Prerequisites and cleanup

Read the module's installed option help before execution. Product-, role-, hardware-, OS-, or vulnerability-specific prerequisites remain mandatory. Mutating modules require a reversible authorized-lab plan; a zero exit code without the module's meaningful result is not a pass.
