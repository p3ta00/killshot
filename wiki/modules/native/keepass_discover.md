# keepass_discover

> **Status — Classified compatibility module:** Route: provider-compatible. Retained evidence exists.

## Synopsis

Search for KeePass-related files and process.

## What it does

`keepass_discover` is an installed NetExec compatibility module described by its official source as: Search for KeePass-related files and process. Its declared protocol surface is smb, and Killshot classifies its implementation route as `provider-compatible`.

## Why and when to use it

Use `keepass_discover` when that source-defined capability is the authorized objective and a stock module is preferable to recreating its protocol behavior. The `provider-compatible` classification tells the operator whether Killshot can supply the connection objects and hooks the module actually uses.

## Prerequisites and permissions

Supply working smb authentication, satisfy the product/role/OS conditions stated by the module, and configure its source-declared options (beginning with: SEARCH_TYPE     Specify what to search, between:). The installed metadata reports `requires_admin=not declared`; an undeclared value is not a promise that low privilege is sufficient.

## Successful output and artifacts

Successful `keepass_discover` output is the module-specific result implied by “Search for KeePass-related files and process”, emitted through its declared hooks (`execute`) and native operations (`module-defined`). Killshot does not turn a zero exit code into fabricated evidence; retained output must contain that meaningful result.

## Usage

```text
killshot smb TARGET -u USER [-p '[REDACTED]'|-H NTLM_HASH|-k] -M keepass_discover [-o NAME=VALUE ...]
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
| Installed source | `/usr/lib/python3/dist-packages/nxc/modules/keepass_discover.py` |

## Module Options

```text
SEARCH_TYPE     Specify what to search, between:
                  PROCESS     Look for running KeePass.exe process only
                  FILES       Look for KeePass-related files (KeePass.config.xml, .kdbx, KeePass.exe) only, may take some time
                  ALL         Look for running KeePass.exe process and KeePass-related files (default)

SEARCH_PATH     Comma-separated remote locations where to search for KeePass-related files (you must add single quotes around the paths if they include spaces)
                Default: 'C:\\Users\\','$env:PROGRAMFILES','env:ProgramFiles(x86)'
```

## Enumerate before running

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-shares execute
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-dir execute --set share=SYSVOL --set folder=.
```

Module check: correlate `keepass_discover` prerequisites with its documented target, privilege, service, and artifact requirements.

**Positive evidence:** the exact share/path is listed and the identity has the required read permission or write permission. Positive output must identify the intended target and authorized identity, not merely show that port 445 responds.

**Stop conditions:** Do not run `keepass_discover` when its documented prerequisite evidence is absent. Also do not run when the exact share/path is absent, access is denied, or read access is being mistaken for write access.

## Examples

## Runnable compatibility command

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M keepass_discover
```

## Evidence

- `results/goad/overlay-modules/keepass_discover.log`

## Routing rule

Native LDAP, SMB, MSSQL, WMI, registry, share, coercion, and connection-object operations remain on the native protocol path. Provider-compatible hooks may use Killshot's execution boundary. A mixed module retains both behaviors.

## Prerequisites and cleanup

Read the module's installed option help before execution. Product-, role-, hardware-, OS-, or vulnerability-specific prerequisites remain mandatory. Mutating modules require a reversible authorized-lab plan; a zero exit code without the module's meaningful result is not a pass.
