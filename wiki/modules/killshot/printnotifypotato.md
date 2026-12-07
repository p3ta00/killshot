# printnotifypotato

> **Status — Environment-blocked:** PrintNotify COM token impersonation | Win10/11, Server 2012-2022 (requires SeImpersonatePrivilege)

## Synopsis

PrintNotify COM token impersonation | Win10/11, Server 2012-2022 (requires SeImpersonatePrivilege)

## What it does

`printnotifypotato` performs a Windows token-impersonation privilege operation: PrintNotify COM token impersonation | Win10/11, Server 2012-2022 (requires SeImpersonatePrivilege). The `printnotifypotato` route supports `generate, execute` and binds to PrintNotifyPotato.

## Why and when to use it

Use it only on an authorized Windows host where the documented impersonation privilege and OS/RPC preconditions match; enumeration should precede execution. The page's exact commands keep the `printnotifypotato` workflow parser-valid and auditable.

## How Killshot runs it

Killshot resolves `printnotifypotato`, renders its implementation-backed arguments, and uses the authenticated provider named by the command. Generate-only actions create a local artifact; execute actions stage and invoke it or call the native client route. Killshot captures provider output and requires a meaningful module result rather than treating exit code zero alone as success.

## Prerequisites and permissions

Provide credentials accepted by one of the documented protocols and the target rights required for: printnotify com token impersonation | win10/11, server 2012-2022 (requires seimpersonateprivilege). Module values are `command`. Execution is gated by `--confirm-sensitive printnotifypotato`.

## Successful output and artifacts

Success for `printnotifypotato` means the provider returns evidence consistent with this purpose: printnotify com token impersonation | win10/11, server 2012-2022 (requires seimpersonateprivilege). Generated files remain local until execute; captured output and status become sanitized local evidence rather than an invented generic success message.

## Important options and modes

Important modes are the declared `generate, execute` actions. The implementation schema for `printnotifypotato` exposes `command`; the Module Options table below gives defaults, required values, secret handling, and the exact tool binding `PrintNotifyPotato`.

## Safety and cleanup

Limit `printnotifypotato` to authorized targets and inspect its exact command before execution. Killshot removes transient target artifacts it owns; preserve only required sanitized evidence. Mutating, detached, transfer, and sensitive modes still require their module-specific rollback or teardown.

## Usage

See [Examples](#examples) for the complete set of parser-validated literal commands for this built-in module.

## Supported Protocols

smb, winrm, ssh

## Actions

- **Actions:** `generate, execute`
- **Tool binding:** `PrintNotifyPotato`
- **Safety:** Exact `--confirm-sensitive printnotifypotato` required for execution.
- **Execution behavior:** Captured output or a module-specific result is required; exit code zero alone is insufficient.

## Module Options

| Variable | Requirement | Meaning |
|---|---|---|
| `command` | required | Single command line to run with the captured token |

## Enumerate before running

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-shares execute
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M inventory execute
```

Module check: correlate `printnotifypotato` prerequisites with its documented target, privilege, service, and artifact requirements.

**Positive evidence:** OS/build, current privileges, token rights, and required service viability match the tool prerequisites. Positive output must identify the intended target and authorized identity, not merely show that port 445 responds.

**Stop conditions:** Do not run `printnotifypotato` when its documented prerequisite evidence is absent. Also do not run when the relevant privilege or service is absent, the OS/build is incompatible, or escalation testing is out of scope.

## Examples

Commands are separated by operator workflow and conditional behavior.

### Generate workflow

```bash
killshot generate -M printnotifypotato --set command='whoami /all'
```

### Execute workflow

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M printnotifypotato execute --set command='whoami /all' --confirm-sensitive printnotifypotato
```

## Evidence

- No module-named retained evidence file was found; rely on the status above and validation reports.

## Cleanup

Killshot retains sanitized local evidence and removes transient target artifacts it owns. Detached modules intentionally outlive the launcher and require explicit tunnel/process teardown. Mutating directory, certificate, GPO, or lab-setup modules require their documented inverse/reset operation.
