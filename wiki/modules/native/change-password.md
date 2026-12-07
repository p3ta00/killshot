# change-password

> **Status — Classified compatibility module:** Route: native-protocol. No independent live result retained.

## Synopsis

Change or reset user passwords via various protocols

## What it does

`change-password` is an installed NetExec compatibility module described by its official source as: Change or reset user passwords via various protocols. Its declared protocol surface is smb, and Killshot classifies its implementation route as `native-protocol`.

## Why and when to use it

Use `change-password` when that source-defined capability is the authorized objective and a stock module is preferable to recreating its protocol behavior. The `native-protocol` classification tells the operator whether Killshot can supply the connection objects and hooks the module actually uses.

## Prerequisites and permissions

Supply working smb authentication, satisfy the product/role/OS conditions stated by the module, and configure its source-declared options (beginning with: Required (one of):). The installed metadata reports `requires_admin=not declared`; an undeclared value is not a promise that low privilege is sufficient.

## Successful output and artifacts

Successful `change-password` output is the module-specific result implied by “Change or reset user passwords via various protocols”, emitted through its declared hooks (`none`) and native operations (`module-defined`). Killshot does not turn a zero exit code into fabricated evidence; retained output must contain that meaningful result.

## Usage

```text
killshot smb TARGET -u USER [-p '[REDACTED]'|-H NTLM_HASH|-k] -M change-password [-o NAME=VALUE ...]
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
| Native connection operations | `module-defined` |
| Requires admin | `not declared` |
| Upstream opsec-safe declaration | `not declared` |
| Installed source | `/usr/lib/python3/dist-packages/nxc/modules/change-password.py` |

## Module Options

```text
Required (one of):
NEWPASS     The new password of the user.
NEWNTHASH   The new NT hash of the user.

Optional:
USER        The user account if the target is not the current user.

Examples
--------
If STATUS_PASSWORD_MUST_CHANGE, STATUS_PASSWORD_EXPIRED or STATUS_NOLOGON_WORKSTATION_TRUST_ACCOUNT (Change password for current user)
    netexec smb <DC_IP> -u username -p '[REDACTED]' -M change-password -o NEWNTHASH='nthash'
    netexec smb <DC_IP> -u username -H oldnthash -M change-password -o NEWPASS='[REDACTED]'

If want to change other user's password (with forcechangepassword priv or admin rights)
    netexec smb <DC_IP> -u username -p '[REDACTED]'word -M change-password -o USER='target_user' NEWPASS='[REDACTED]'
    netexec smb <DC_IP> -u username -p '[REDACTED]'word -M change-password -o USER='target_user' NEWNTHASH='target_user_newnthash'
```

## Enumerate before running

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-shares execute
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-sessions execute
```

Module check: correlate `change-password` prerequisites with its documented target, privilege, service, and artifact requirements.

**Positive evidence:** domain identity, directory reachability, and the exact account or AD object permission are confirmed. Positive output must identify the intended target and authorized identity, not merely show that port 445 responds.

**Stop conditions:** Do not run `change-password` when its documented prerequisite evidence is absent. Also do not run when the domain context is absent, object rights are unverified, or the mutation lacks explicit authorization.

## Examples

## Runnable compatibility command

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M change-password
```

## Evidence

- No module-named retained evidence file was found.

## Routing rule

Native LDAP, SMB, MSSQL, WMI, registry, share, coercion, and connection-object operations remain on the native protocol path. Provider-compatible hooks may use Killshot's execution boundary. A mixed module retains both behaviors.

## Prerequisites and cleanup

Read the module's installed option help before execution. Product-, role-, hardware-, OS-, or vulnerability-specific prerequisites remain mandatory. Mutating modules require a reversible authorized-lab plan; a zero exit code without the module's meaningful result is not a pass.
