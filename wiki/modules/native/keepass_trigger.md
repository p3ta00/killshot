# keepass_trigger

> **Status — Classified compatibility module:** Route: provider-compatible. No independent live result retained.

## Synopsis

Set up a malicious KeePass trigger to export the database in cleartext.

## What it does

`keepass_trigger` is an installed NetExec compatibility module described by its official source as: Set up a malicious KeePass trigger to export the database in cleartext. Its declared protocol surface is smb, and Killshot classifies its implementation route as `provider-compatible`.

## Why and when to use it

Use `keepass_trigger` when that source-defined capability is the authorized objective and a stock module is preferable to recreating its protocol behavior. The `provider-compatible` classification tells the operator whether Killshot can supply the connection objects and hooks the module actually uses.

## Prerequisites and permissions

Supply working smb authentication, satisfy the product/role/OS conditions stated by the module, and configure its source-declared options (beginning with: ACTION (mandatory)      Performs one of the following actions, specified by the user:). The installed metadata reports `requires_admin=not declared`; an undeclared value is not a promise that low privilege is sufficient.

## Successful output and artifacts

Successful `keepass_trigger` output is the module-specific result implied by “Set up a malicious KeePass trigger to export the database in cleartext”, emitted through its declared hooks (`execute`) and native operations (`module-defined`). Killshot does not turn a zero exit code into fabricated evidence; retained output must contain that meaningful result.

## Usage

```text
killshot smb TARGET -u USER [-p '[REDACTED]'|-H NTLM_HASH|-k] -M keepass_trigger [-o NAME=VALUE ...]
```

## Supported Protocols

smb

## Actions

`execute`

| Property | Value |
|---|---|
| Killshot route | `provider-compatible` |
| Supported protocols from installed source | `smb` |
| Generic execution hooks | `execute` |
| Native connection operations | `module-defined` |
| Requires admin | `not declared` |
| Upstream opsec-safe declaration | `not declared` |
| Installed source | `/usr/lib/python3/dist-packages/nxc/modules/keepass_trigger.py` |

## Module Options

```text
ACTION (mandatory)      Performs one of the following actions, specified by the user:
                          ADD           insert a new malicious trigger into KEEPASS_CONFIG_PATH's specified file
                          CHECK         check if a malicious trigger is currently set in KEEPASS_CONFIG_PATH's
                                        specified file
                          RESTART       restart KeePass using a Windows service (used to force trigger reload),
                                        if multiple KeePass process are running, rely on USER option
                          POLL          search for EXPORT_NAME file in EXPORT_PATH folder
                                        (until found, or manually exited by the user)
                          CLEAN         remove malicious trigger from KEEPASS_CONFIG_PATH as well as database
                                        export files from EXPORT_PATH
                          ALL           performs ADD, CHECK, RESTART, POLL, CLEAN actions one after the other

KEEPASS_CONFIG_PATH     Path of the remote KeePass configuration file where to add a malicious trigger
                        (used by ADD, CHECK and CLEAN actions)
USER                    Targeted user running KeePass, used to restart the appropriate process
                        (used by RESTART action)

EXPORT_NAME             Name of the database export file, default: export.xml
EXPORT_PATH             Path where to export the KeePass database in cleartext
                        default: C:\\Users\\Public, %APPDATA% works well too for user permissions

PSH_EXEC_METHOD         Powershell execution method, may avoid detections depending on the AV/EDR in use
                        (while no 'malicious' command is executed):
                          ENCODE        run scripts through encoded oneliners
                          PS1           run scripts through a file dropped in C:\\Windows\\Temp (default)

Not all variables used by the module are available as options (ex: trigger name, temp folder path, etc.),
but they can still be easily edited in the module __init__ code if needed
```

## Enumerate before running

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-shares execute
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-sessions execute
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M inventory execute
```

Module check: correlate `keepass_trigger` prerequisites with its documented target, privilege, service, and artifact requirements.

**Positive evidence:** current user context, privilege level, target process or credential store, and authorized collection scope are established. Positive output must identify the intended target and authorized identity, not merely show that port 445 responds.

**Stop conditions:** Do not run `keepass_trigger` when its documented prerequisite evidence is absent. Also do not run when required privilege or process is absent, protections block safe collection, or credential access is not explicitly authorized.

## Examples

## Runnable compatibility command

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M keepass_trigger
```

## Evidence

- No module-named retained evidence file was found.

## Routing rule

Native LDAP, SMB, MSSQL, WMI, registry, share, coercion, and connection-object operations remain on the native protocol path. Provider-compatible hooks may use Killshot's execution boundary. A mixed module retains both behaviors.

## Prerequisites and cleanup

Read the module's installed option help before execution. Product-, role-, hardware-, OS-, or vulnerability-specific prerequisites remain mandatory. Mutating modules require a reversible authorized-lab plan; a zero exit code without the module's meaningful result is not a pass.
