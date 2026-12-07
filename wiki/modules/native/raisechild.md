# raisechild

> **Status — Classified compatibility module:** Route: native-protocol. No independent live result retained.

## Synopsis

Compromise parent domain from child domain via trust abuse

## What it does

`raisechild` is an installed NetExec compatibility module described by its official source as: Compromise parent domain from child domain via trust abuse. Its declared protocol surface is ldap, and Killshot classifies its implementation route as `native-protocol`.

## Why and when to use it

Use `raisechild` when that source-defined capability is the authorized objective and a stock module is preferable to recreating its protocol behavior. The `native-protocol` classification tells the operator whether Killshot can supply the connection objects and hooks the module actually uses.

## Prerequisites and permissions

Supply working ldap authentication, satisfy the product/role/OS conditions stated by the module, and configure its source-declared options (beginning with: Forge a Kerberos TGT using the child domain's krbtgt hash, with an extra SID targeting privileged groups in the parent domain.). The installed metadata reports `requires_admin=not declared`; an undeclared value is not a promise that low privilege is sufficient.

## Successful output and artifacts

Successful `raisechild` output is the module-specific result implied by “Compromise parent domain from child domain via trust abuse”, emitted through its declared hooks (`none`) and native operations (`search`). Killshot does not turn a zero exit code into fabricated evidence; retained output must contain that meaningful result.

## Usage

```text
killshot ldap TARGET -u USER [-p '[REDACTED]'|-H NTLM_HASH|-k] -M raisechild [-o NAME=VALUE ...]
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
| Installed source | `/usr/lib/python3/dist-packages/nxc/modules/raisechild.py` |

## Module Options

```text
Forge a Kerberos TGT using the child domain's krbtgt hash, with an extra SID targeting privileged groups in the parent domain.
Requires an existing trust with the parent.

USER        Target username to forge the ticket for (default: Administrator)
USER_ID     RID used as the user ID in the PAC (default: 500)
RID         RID used for the extra SID (default: 519 = Enterprise Admins)
ETYPE       Encryption type for the ticket: rc4, aes128, aes256 (default: rc4)

Examples:
netexec ldap <ip> -u <username> -p '[REDACTED]' -M raisechild -o USER=DC01$
netexec ldap <ip> -u <username> -p '[REDACTED]' -M raisechild -o USER_ID=1001
netexec ldap <ip> -u <username> -p '[REDACTED]' -M raisechild -o RID=512
netexec ldap <ip> -u <username> -p '[REDACTED]' -M raisechild -o ETYPE=aes256
```

## Examples

## Not runnable through Killshot

No command is shown because the protocol/module is unavailable through the current parser; syntax is not invented.

- Killshot CLI does not accept installed source protocol(s): ldap

## Evidence

- No module-named retained evidence file was found.

## Routing rule

Native LDAP, SMB, MSSQL, WMI, registry, share, coercion, and connection-object operations remain on the native protocol path. Provider-compatible hooks may use Killshot's execution boundary. A mixed module retains both behaviors.

## Prerequisites and cleanup

Read the module's installed option help before execution. Product-, role-, hardware-, OS-, or vulnerability-specific prerequisites remain mandatory. Mutating modules require a reversible authorized-lab plan; a zero exit code without the module's meaningful result is not a pass.
