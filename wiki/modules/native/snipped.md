# snipped

> **Status — Classified compatibility module:** Route: native-protocol. No independent live result retained.

## Synopsis

Downloads screenshots taken by the (new) Snipping Tool.

## What it does

`snipped` is an installed NetExec compatibility module described by its official source as: Downloads screenshots taken by the (new) Snipping Tool. Its declared protocol surface is smb, and Killshot classifies its implementation route as `native-protocol`.

## Why and when to use it

Use `snipped` when that source-defined capability is the authorized objective and a stock module is preferable to recreating its protocol behavior. The `native-protocol` classification tells the operator whether Killshot can supply the connection objects and hooks the module actually uses.

## Prerequisites and permissions

Supply working smb authentication, satisfy the product/role/OS conditions stated by the module, and configure its source-declared options (beginning with: USERS: Download only specified user(s); format: -o USERS=user1,user2,user3). The installed metadata reports `requires_admin=not declared`; an undeclared value is not a promise that low privilege is sufficient.

## Successful output and artifacts

Successful `snipped` output is the module-specific result implied by “Downloads screenshots taken by the (new) Snipping Tool”, emitted through its declared hooks (`none`) and native operations (`module-defined`). Killshot does not turn a zero exit code into fabricated evidence; retained output must contain that meaningful result.

## Usage

```text
killshot smb TARGET -u USER [-p '[REDACTED]'|-H NTLM_HASH|-k] -M snipped [-o NAME=VALUE ...]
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
| Installed source | `/usr/lib/python3/dist-packages/nxc/modules/snipped.py` |

## Module Options

```text
USERS: Download only specified user(s); format: -o USERS=user1,user2,user3
```

## Enumerate before running

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-shares execute
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-dir execute --set share=SYSVOL --set folder=.
```

Module check: correlate `snipped` prerequisites with its documented target, privilege, service, and artifact requirements.

**Positive evidence:** the exact share/path is listed and the identity has the required read permission or write permission. Positive output must identify the intended target and authorized identity, not merely show that port 445 responds.

**Stop conditions:** Do not run `snipped` when its documented prerequisite evidence is absent. Also do not run when the exact share/path is absent, access is denied, or read access is being mistaken for write access.

## Examples

## Runnable compatibility command

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M snipped
```

## Evidence

- No module-named retained evidence file was found.

## Routing rule

Native LDAP, SMB, MSSQL, WMI, registry, share, coercion, and connection-object operations remain on the native protocol path. Provider-compatible hooks may use Killshot's execution boundary. A mixed module retains both behaviors.

## Prerequisites and cleanup

Read the module's installed option help before execution. Product-, role-, hardware-, OS-, or vulnerability-specific prerequisites remain mandatory. Mutating modules require a reversible authorized-lab plan; a zero exit code without the module's meaningful result is not a pass.
