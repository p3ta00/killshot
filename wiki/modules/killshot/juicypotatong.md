# juicypotatong

> **Status — Environment-blocked:** COM hijack → SYSTEM, no BITS needed | Win10/11, Server 2019/2022 (requires SeImpersonatePrivilege)

## Synopsis

COM hijack → SYSTEM, no BITS needed | Win10/11, Server 2019/2022 (requires SeImpersonatePrivilege)

## What it does

`juicypotatong` performs a Windows token-impersonation privilege operation: COM hijack → SYSTEM, no BITS needed | Win10/11, Server 2019/2022 (requires SeImpersonatePrivilege). The `juicypotatong` route supports `generate, execute` and binds to JuicyPotatoNG.

## Why and when to use it

Use it only on an authorized Windows host where the documented impersonation privilege and OS/RPC preconditions match; enumeration should precede execution. The page's exact commands keep the `juicypotatong` workflow parser-valid and auditable.

## How Killshot runs it

Killshot resolves `juicypotatong`, renders its implementation-backed arguments, and uses the authenticated provider named by the command. Generate-only actions create a local artifact; execute actions stage and invoke it or call the native client route. Killshot captures provider output and requires a meaningful module result rather than treating exit code zero alone as success.

## Prerequisites and permissions

Provide credentials accepted by one of the documented protocols and the target rights required for: com hijack → system, no bits needed | win10/11, server 2019/2022 (requires seimpersonateprivilege). Module values are `command`. Execution is gated by `--confirm-sensitive juicypotatong`.

## Successful output and artifacts

Success for `juicypotatong` means the provider returns evidence consistent with this purpose: com hijack → system, no bits needed | win10/11, server 2019/2022 (requires seimpersonateprivilege). Generated files remain local until execute; captured output and status become sanitized local evidence rather than an invented generic success message.

## Important options and modes

Important modes are the declared `generate, execute` actions. The implementation schema for `juicypotatong` exposes `command`; the Module Options table below gives defaults, required values, secret handling, and the exact tool binding `JuicyPotatoNG`.

## Safety and cleanup

Limit `juicypotatong` to authorized targets and inspect its exact command before execution. Killshot removes transient target artifacts it owns; preserve only required sanitized evidence. Mutating, detached, transfer, and sensitive modes still require their module-specific rollback or teardown.

## Usage

See [Examples](#examples) for the complete set of parser-validated literal commands for this built-in module.

## Supported Protocols

smb, winrm, ssh

## Actions

- **Actions:** `generate, execute`
- **Tool binding:** `JuicyPotatoNG`
- **Safety:** Exact `--confirm-sensitive juicypotatong` required for execution.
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

Module check: correlate `juicypotatong` prerequisites with its documented target, privilege, service, and artifact requirements.

**Positive evidence:** OS/build, current privileges, token rights, and required service viability match the tool prerequisites. Positive output must identify the intended target and authorized identity, not merely show that port 445 responds.

**Stop conditions:** Do not run `juicypotatong` when its documented prerequisite evidence is absent. Also do not run when the relevant privilege or service is absent, the OS/build is incompatible, or escalation testing is out of scope.

## Examples

Commands are separated by operator workflow and conditional behavior.

### Generate workflow

```bash
killshot generate -M juicypotatong --set command='whoami /all'
```

### Execute workflow

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M juicypotatong execute --set command='whoami /all' --confirm-sensitive juicypotatong
```

## Evidence

- No module-named retained evidence file was found; rely on the status above and validation reports.

## Cleanup

Killshot retains sanitized local evidence and removes transient target artifacts it owns. Detached modules intentionally outlive the launcher and require explicit tunnel/process teardown. Mutating directory, certificate, GPO, or lab-setup modules require their documented inverse/reset operation.
