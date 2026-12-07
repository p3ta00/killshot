# aws-credentials

> **Status — Classified compatibility module:** Route: provider-compatible. Retained evidence exists.

## Synopsis

Search for aws credentials files.

## What it does

`aws-credentials` is an installed NetExec compatibility module described by its official source as: Search for aws credentials files. Its declared protocol surface is ssh, smb, winrm, and Killshot classifies its implementation route as `provider-compatible`.

## Why and when to use it

Use `aws-credentials` when that source-defined capability is the authorized objective and a stock module is preferable to recreating its protocol behavior. The `provider-compatible` classification tells the operator whether Killshot can supply the connection objects and hooks the module actually uses.

## Prerequisites and permissions

Supply working ssh, smb, winrm authentication, satisfy the product/role/OS conditions stated by the module, and configure its source-declared options (beginning with: SEARCH_PATH_LINUX       Linux location where to search for aws credentials related files). The installed metadata reports `requires_admin=not declared`; an undeclared value is not a promise that low privilege is sufficient.

## Successful output and artifacts

Successful `aws-credentials` output is the module-specific result implied by “Search for aws credentials files”, emitted through its declared hooks (`execute`) and native operations (`module-defined`). Killshot does not turn a zero exit code into fabricated evidence; retained output must contain that meaningful result.

## Usage

```text
killshot ssh TARGET -u USER [-p '[REDACTED]'|-H NTLM_HASH|-k] -M aws-credentials [-o NAME=VALUE ...]
```

## Supported Protocols

ssh, smb, winrm

## Actions

`execute`

| Property | Value |
|---|---|
| Killshot route | `provider-compatible` |
| Supported protocols from installed source | `ssh, smb, winrm` |
| Generic execution hooks | `execute` |
| Native connection operations | `module-defined` |
| Requires admin | `not declared` |
| Upstream opsec-safe declaration | `not declared` |
| Installed source | `/usr/lib/python3/dist-packages/nxc/modules/aws-credentials.py` |

## Module Options

```text
SEARCH_PATH_LINUX       Linux location where to search for aws credentials related files
                        Default: "'/home/' '/tmp/'"

SEARCH_PATH_WIN         Windows locations where to search for aws credentials related files
                        Default: "'C:\\Users\\', 'C:\\ProgramData\\AWSCLI\\', 'C:\\Temp\\'"
```

## Enumerate before running

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-shares execute
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-sessions execute
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M inventory execute
```

Module check: correlate `aws-credentials` prerequisites with its documented target, privilege, service, and artifact requirements.

**Positive evidence:** current user context, privilege level, target process or credential store, and authorized collection scope are established. Positive output must identify the intended target and authorized identity, not merely show that port 445 responds.

**Stop conditions:** Do not run `aws-credentials` when its documented prerequisite evidence is absent. Also do not run when required privilege or process is absent, protections block safe collection, or credential access is not explicitly authorized.

## Examples

## Runnable compatibility command

```bash
killshot ssh 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M aws-credentials
```

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M aws-credentials
```

```bash
killshot winrm 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M aws-credentials
```

## Evidence

- `results/goad/overlay-modules/aws-credentials.log`

## Routing rule

Native LDAP, SMB, MSSQL, WMI, registry, share, coercion, and connection-object operations remain on the native protocol path. Provider-compatible hooks may use Killshot's execution boundary. A mixed module retains both behaviors.

## Prerequisites and cleanup

Read the module's installed option help before execution. Product-, role-, hardware-, OS-, or vulnerability-specific prerequisites remain mandatory. Mutating modules require a reversible authorized-lab plan; a zero exit code without the module's meaningful result is not a pass.
