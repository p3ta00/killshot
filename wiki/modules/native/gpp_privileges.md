# gpp_privileges

> **Status — Classified compatibility module:** Route: native-protocol. Retained evidence exists.

## Synopsis

Extracts privileges assigned via GPOs and resolves SIDs via LDAP.

## What it does

`gpp_privileges` is an installed NetExec compatibility module described by its official source as: Extracts privileges assigned via GPOs and resolves SIDs via LDAP. Its declared protocol surface is smb, and Killshot classifies its implementation route as `native-protocol`.

## Why and when to use it

Use `gpp_privileges` when that source-defined capability is the authorized objective and a stock module is preferable to recreating its protocol behavior. The `native-protocol` classification tells the operator whether Killshot can supply the connection objects and hooks the module actually uses.

## Prerequisites and permissions

Supply working smb authentication, satisfy the product/role/OS conditions stated by the module, and configure its source-declared options (beginning with: NO_LDAP      If set to True, disables LDAP queries for resolving SIDs.). The installed metadata reports `requires_admin=not declared`; an undeclared value is not a promise that low privilege is sufficient.

## Successful output and artifacts

Successful `gpp_privileges` output is the module-specific result implied by “Extracts privileges assigned via GPOs and resolves SIDs via LDAP”, emitted through its declared hooks (`none`) and native operations (`spider`). Killshot does not turn a zero exit code into fabricated evidence; retained output must contain that meaningful result.

## Usage

```text
killshot smb TARGET -u USER [-p '[REDACTED]'|-H NTLM_HASH|-k] -M gpp_privileges [-o NAME=VALUE ...]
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
| Native connection operations | `spider` |
| Requires admin | `not declared` |
| Upstream opsec-safe declaration | `not declared` |
| Installed source | `/usr/lib/python3/dist-packages/nxc/modules/gpp_privileges.py` |

## Module Options

```text
NO_LDAP      If set to True, disables LDAP queries for resolving SIDs.
```

## Enumerate before running

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-shares execute
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-sessions execute
```

Module check: correlate `gpp_privileges` prerequisites with its documented target, privilege, service, and artifact requirements.

**Positive evidence:** domain identity, directory reachability, and the exact account or AD object permission are confirmed. Positive output must identify the intended target and authorized identity, not merely show that port 445 responds.

**Stop conditions:** Do not run `gpp_privileges` when its documented prerequisite evidence is absent. Also do not run when the domain context is absent, object rights are unverified, or the mutation lacks explicit authorization.

## Examples

## Runnable compatibility command

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M gpp_privileges
```

## Evidence

- `results/goad/tier1/srv02-gpp_privileges.log`

## Routing rule

Native LDAP, SMB, MSSQL, WMI, registry, share, coercion, and connection-object operations remain on the native protocol path. Provider-compatible hooks may use Killshot's execution boundary. A mixed module retains both behaviors.

## Prerequisites and cleanup

Read the module's installed option help before execution. Product-, role-, hardware-, OS-, or vulnerability-specific prerequisites remain mandatory. Mutating modules require a reversible authorized-lab plan; a zero exit code without the module's meaningful result is not a pass.
