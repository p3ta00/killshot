# sharpchrome

> **Status — Built / not independently live-validated:** Chrome credential extraction

## Synopsis

Chrome credential extraction

## What it does

`sharpchrome` performs a sensitive credential, identity, or configuration operation: Chrome credential extraction. The `sharpchrome` route supports `generate, execute` and binds to SharpChrome.

## Why and when to use it

Use it only when the named credential, ticket, policy, or directory objective is in scope and retained output can be protected as sensitive evidence. The page's exact commands keep the `sharpchrome` workflow parser-valid and auditable.

## How Killshot runs it

Killshot resolves `sharpchrome`, renders its implementation-backed arguments, and uses the authenticated provider named by the command. Generate-only actions create a local artifact; execute actions stage and invoke it or call the native client route. Killshot captures provider output and requires a meaningful module result rather than treating exit code zero alone as success.

## Prerequisites and permissions

Provide credentials accepted by one of the documented protocols and the target rights required for: chrome credential extraction. Module values are `command`, `extra`. Execution is gated by `--confirm-sensitive sharpchrome`.

## Successful output and artifacts

Success for `sharpchrome` means the provider returns evidence consistent with this purpose: chrome credential extraction. Generated files remain local until execute; captured output and status become sanitized local evidence rather than an invented generic success message.

## Important options and modes

Important modes are the declared `generate, execute` actions. The implementation schema for `sharpchrome` exposes `command`, `extra`; the Module Options table below gives defaults, required values, secret handling, and the exact tool binding `SharpChrome`.

## Safety and cleanup

Limit `sharpchrome` to authorized targets and inspect its exact command before execution. Killshot removes transient target artifacts it owns; preserve only required sanitized evidence. Mutating, detached, transfer, and sensitive modes still require their module-specific rollback or teardown.

## Usage

See [Examples](#examples) for the complete set of parser-validated literal commands for this built-in module.

## Supported Protocols

smb, winrm, ssh

## Actions

- **Actions:** `generate, execute`
- **Tool binding:** `SharpChrome`
- **Safety:** Exact `--confirm-sensitive sharpchrome` required for execution.
- **Execution behavior:** Captured output or a module-specific result is required; exit code zero alone is insufficient.

## Module Options

| Variable | Requirement | Meaning |
|---|---|---|
| `command` | default `logins` | Module argument |
| `extra` | default `` | Module argument |

## Enumerate before running

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-shares execute
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-sessions execute
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M inventory execute
```

Module check: correlate `sharpchrome` prerequisites with its documented target, privilege, service, and artifact requirements.

**Positive evidence:** current user context, privilege level, target process or credential store, and authorized collection scope are established. Positive output must identify the intended target and authorized identity, not merely show that port 445 responds.

**Stop conditions:** Do not run `sharpchrome` when its documented prerequisite evidence is absent. Also do not run when required privilege or process is absent, protections block safe collection, or credential access is not explicitly authorized.

## Examples

Commands are separated by operator workflow and conditional behavior.

### Generate workflow

```bash
killshot generate -M sharpchrome
```

### Execute workflow

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M sharpchrome execute --confirm-sensitive sharpchrome
```

## Evidence

- No module-named retained evidence file was found; rely on the status above and validation reports.

## Cleanup

Killshot retains sanitized local evidence and removes transient target artifacts it owns. Detached modules intentionally outlive the launcher and require explicit tunnel/process teardown. Mutating directory, certificate, GPO, or lab-setup modules require their documented inverse/reset operation.
