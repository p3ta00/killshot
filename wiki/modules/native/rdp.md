# rdp

> **Status — Classified compatibility module:** Route: native-protocol. No independent live result retained.

## Synopsis

Enables/Disables RDP

## What it does

`rdp` is an installed NetExec compatibility module described by its official source as: Enables/Disables RDP. Its declared protocol surface is smb, wmi, and Killshot classifies its implementation route as `native-protocol`.

## Why and when to use it

Use `rdp` when that source-defined capability is the authorized objective and a stock module is preferable to recreating its protocol behavior. The `native-protocol` classification tells the operator whether Killshot can supply the connection objects and hooks the module actually uses.

## Prerequisites and permissions

Supply working smb, wmi authentication, satisfy the product/role/OS conditions stated by the module, and configure its source-declared options (beginning with: ACTION          Enable/Disable RDP (choices: enable, disable, enable-ram, disable-ram)). The installed metadata reports `requires_admin=not declared`; an undeclared value is not a promise that low privilege is sufficient.

## Successful output and artifacts

Successful `rdp` output is the module-specific result implied by “Enables/Disables RDP”, emitted through its declared hooks (`none`) and native operations (`module-defined`). Killshot does not turn a zero exit code into fabricated evidence; retained output must contain that meaningful result.

## Usage

```text
killshot smb TARGET -u USER [-p '[REDACTED]'|-H NTLM_HASH|-k] -M rdp [-o NAME=VALUE ...]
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
| Native connection operations | `module-defined` |
| Requires admin | `not declared` |
| Upstream opsec-safe declaration | `not declared` |
| Installed source | `/usr/lib/python3/dist-packages/nxc/modules/rdp.py` |

## Module Options

```text
ACTION          Enable/Disable RDP (choices: enable, disable, enable-ram, disable-ram)
METHOD          wmi(ncacn_ip_tcp)/smb(ncacn_np) (choices: wmi, smb, default is wmi)
OLD             For old version system (under NT6, like: server 2003)
DCOM-TIMEOUT    Set the Dcom connection timeout for WMI method (Default is 10 seconds)
nxc smb 192.168.1.1 -u {user} -p '[REDACTED]' -M rdp -o ACTION={enable, disable, enable-ram, disable-ram} {OLD=true} {DCOM-TIMEOUT=5}
nxc smb 192.168.1.1 -u {user} -p '[REDACTED]' -M rdp -o METHOD=smb ACTION={enable, disable, enable-ram, disable-ram}
nxc smb 192.168.1.1 -u {user} -p '[REDACTED]' -M rdp -o METHOD=wmi ACTION={enable, disable, enable-ram, disable-ram} {OLD=true} {DCOM-TIMEOUT=5}
```

## Enumerate before running

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-shares execute
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M inventory execute
```

Module check: correlate `rdp` prerequisites with its documented target, privilege, service, and artifact requirements.

**Positive evidence:** OS/build, current privileges, token rights, and required service viability match the tool prerequisites. Positive output must identify the intended target and authorized identity, not merely show that port 445 responds.

**Stop conditions:** Do not run `rdp` when its documented prerequisite evidence is absent. Also do not run when the relevant privilege or service is absent, the OS/build is incompatible, or escalation testing is out of scope.

## Examples

## Runnable compatibility command

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M rdp -o ACTION=audit-action
```

## Evidence

- No module-named retained evidence file was found.

## Routing rule

Native LDAP, SMB, MSSQL, WMI, registry, share, coercion, and connection-object operations remain on the native protocol path. Provider-compatible hooks may use Killshot's execution boundary. A mixed module retains both behaviors.

## Prerequisites and cleanup

Read the module's installed option help before execution. Product-, role-, hardware-, OS-, or vulnerability-specific prerequisites remain mandatory. Mutating modules require a reversible authorized-lab plan; a zero exit code without the module's meaningful result is not a pass.
