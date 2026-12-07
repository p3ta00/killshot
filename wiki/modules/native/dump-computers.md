# dump-computers

> **Status — Classified compatibility module:** Route: native-protocol. No independent live result retained.

## Synopsis

Dumps FQDN and OS of all computers in the domain

## What it does

`dump-computers` is an installed NetExec compatibility module described by its official source as: Dumps FQDN and OS of all computers in the domain. Its declared protocol surface is ldap, and Killshot classifies its implementation route as `native-protocol`.

## Why and when to use it

Use `dump-computers` when that source-defined capability is the authorized objective and a stock module is preferable to recreating its protocol behavior. The `native-protocol` classification tells the operator whether Killshot can supply the connection objects and hooks the module actually uses.

## Prerequisites and permissions

Supply working ldap authentication, satisfy the product/role/OS conditions stated by the module, and configure its source-declared options (beginning with: TYPE        Only dump NETBIOS or FQDN instead of 'FQDN (OS Version)'). The installed metadata reports `requires_admin=not declared`; an undeclared value is not a promise that low privilege is sufficient.

## Successful output and artifacts

Successful `dump-computers` output is the module-specific result implied by “Dumps FQDN and OS of all computers in the domain”, emitted through its declared hooks (`none`) and native operations (`search`). Killshot does not turn a zero exit code into fabricated evidence; retained output must contain that meaningful result.

## Usage

```text
killshot ldap TARGET -u USER [-p '[REDACTED]'|-H NTLM_HASH|-k] -M dump-computers [-o NAME=VALUE ...]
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
| Native connection operations | `search` |
| Requires admin | `not declared` |
| Upstream opsec-safe declaration | `not declared` |
| Installed source | `/usr/lib/python3/dist-packages/nxc/modules/dump-computers.py` |

## Module Options

```text
TYPE        Only dump NETBIOS or FQDN instead of 'FQDN (OS Version)'
OUTPUT      Output to file in addition to printing to console

Examples
--------
netexec ldap $DC-IP -u $username -p '[REDACTED]' -M dump-computers
netexec ldap $DC-IP -u $username -p '[REDACTED]' -M dump-computers -o TYPE=netbios
netexec ldap $DC-IP -u $username -p '[REDACTED]' -M dump-computers -o TYPE=fqdn
netexec ldap $DC-IP -u $username -p '[REDACTED]' -M dump-computers -o TYPE=netbios OUTPUT=<location>
```

## Examples

## Not runnable through Killshot

No command is shown because the protocol/module is unavailable through the current parser; syntax is not invented.

- Killshot CLI does not accept installed source protocol(s): ldap
- No corresponding official wiki page/content match found
- Source direct option access does not by itself establish requiredness: OUTPUT, TYPE

## Evidence

- No module-named retained evidence file was found.

## Routing rule

Native LDAP, SMB, MSSQL, WMI, registry, share, coercion, and connection-object operations remain on the native protocol path. Provider-compatible hooks may use Killshot's execution boundary. A mixed module retains both behaviors.

## Prerequisites and cleanup

Read the module's installed option help before execution. Product-, role-, hardware-, OS-, or vulnerability-specific prerequisites remain mandatory. Mutating modules require a reversible authorized-lab plan; a zero exit code without the module's meaningful result is not a pass.
