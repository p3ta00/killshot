# efspotato

> **Status — Environment-blocked:** EFS RPC → SYSTEM | Win10, Server 2016-2019 (requires SeImpersonatePrivilege)

## Synopsis

EFS RPC → SYSTEM | Win10, Server 2016-2019 (requires SeImpersonatePrivilege)

## What it does

`efspotato` performs a Windows token-impersonation privilege operation: EFS RPC → SYSTEM | Win10, Server 2016-2019 (requires SeImpersonatePrivilege). The `efspotato` route supports `generate, execute` and binds to EfsPotato.

## Why and when to use it

Use it only on an authorized Windows host where the documented impersonation privilege and OS/RPC preconditions match; enumeration should precede execution. The page's exact commands keep the `efspotato` workflow parser-valid and auditable.

## How Killshot runs it

Killshot resolves `efspotato`, renders its implementation-backed arguments, and uses the authenticated provider named by the command. Generate-only actions create a local artifact; execute actions stage and invoke it or call the native client route. Killshot captures provider output and requires a meaningful module result rather than treating exit code zero alone as success.

## Prerequisites and permissions

Provide credentials accepted by one of the documented protocols and the target rights required for: efs rpc → system | win10, server 2016-2019 (requires seimpersonateprivilege). Module values are `command`. Execution is gated by `--confirm-sensitive efspotato`.

## Successful output and artifacts

Success for `efspotato` means the provider returns evidence consistent with this purpose: efs rpc → system | win10, server 2016-2019 (requires seimpersonateprivilege). Generated files remain local until execute; captured output and status become sanitized local evidence rather than an invented generic success message.

## Important options and modes

Important modes are the declared `generate, execute` actions. The implementation schema for `efspotato` exposes `command`; the Module Options table below gives defaults, required values, secret handling, and the exact tool binding `EfsPotato`.

## Safety and cleanup

Limit `efspotato` to authorized targets and inspect its exact command before execution. Killshot removes transient target artifacts it owns; preserve only required sanitized evidence. Mutating, detached, transfer, and sensitive modes still require their module-specific rollback or teardown.

## Usage

See [Examples](#examples) for the complete set of parser-validated literal commands for this built-in module.

## Supported Protocols

smb, winrm, ssh

## Actions

- **Actions:** `generate, execute`
- **Tool binding:** `EfsPotato`
- **Safety:** Exact `--confirm-sensitive efspotato` required for execution.
- **Execution behavior:** Captured output or a module-specific result is required; exit code zero alone is insufficient.

## Module Options

| Variable | Requirement | Meaning |
|---|---|---|
| `command` | required | Command to run as SYSTEM |

## Enumerate before running

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-shares execute
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M inventory execute
```

Module check: correlate `efspotato` prerequisites with its documented target, privilege, service, and artifact requirements.

**Positive evidence:** OS/build, current privileges, token rights, and required service viability match the tool prerequisites. Positive output must identify the intended target and authorized identity, not merely show that port 445 responds.

**Stop conditions:** Do not run `efspotato` when its documented prerequisite evidence is absent. Also do not run when the relevant privilege or service is absent, the OS/build is incompatible, or escalation testing is out of scope.

## Examples

Commands are separated by operator workflow and conditional behavior.

### Generate workflow

```bash
killshot generate -M efspotato --set command='whoami /all'
```

### Execute workflow

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M efspotato execute --set command='whoami /all' --confirm-sensitive efspotato
```

## Evidence

- No module-named retained evidence file was found; rely on the status above and validation reports.

## Cleanup

Killshot retains sanitized local evidence and removes transient target artifacts it owns. Detached modules intentionally outlive the launcher and require explicit tunnel/process teardown. Mutating directory, certificate, GPO, or lab-setup modules require their documented inverse/reset operation.
