# sharpdpapi

> **Status — Live-validated:** DPAPI credential extraction

## Synopsis

DPAPI credential extraction

## What it does

`sharpdpapi` performs a sensitive credential, identity, or configuration operation: DPAPI credential extraction. The `sharpdpapi` route supports `generate, execute` and binds to SharpDPAPI.

## Why and when to use it

Use it only when the named credential, ticket, policy, or directory objective is in scope and retained output can be protected as sensitive evidence. The page's exact commands keep the `sharpdpapi` workflow parser-valid and auditable.

## How Killshot runs it

Killshot resolves `sharpdpapi`, renders its implementation-backed arguments, and uses the authenticated provider named by the command. Generate-only actions create a local artifact; execute actions stage and invoke it or call the native client route. Killshot captures provider output and requires a meaningful module result rather than treating exit code zero alone as success.

## Prerequisites and permissions

Provide credentials accepted by one of the documented protocols and the target rights required for: dpapi credential extraction. Module values are `command`, `extra`. Execution is gated by `--confirm-sensitive sharpdpapi`.

## Successful output and artifacts

Success for `sharpdpapi` means the provider returns evidence consistent with this purpose: dpapi credential extraction. Generated files remain local until execute; captured output and status become sanitized local evidence rather than an invented generic success message.

## Important options and modes

Important modes are the declared `generate, execute` actions. The implementation schema for `sharpdpapi` exposes `command`, `extra`; the Module Options table below gives defaults, required values, secret handling, and the exact tool binding `SharpDPAPI`.

## Safety and cleanup

Limit `sharpdpapi` to authorized targets and inspect its exact command before execution. Killshot removes transient target artifacts it owns; preserve only required sanitized evidence. Mutating, detached, transfer, and sensitive modes still require their module-specific rollback or teardown.

## Usage

See [Examples](#examples) for the complete set of parser-validated literal commands for this built-in module.

## Supported Protocols

smb, winrm, ssh

## Actions

- **Actions:** `generate, execute`
- **Tool binding:** `SharpDPAPI`
- **Safety:** Exact `--confirm-sensitive sharpdpapi` required for execution.
- **Execution behavior:** Captured output or a module-specific result is required; exit code zero alone is insufficient.

## Module Options

| Variable | Requirement | Meaning |
|---|---|---|
| `command` | default `triage` | Module argument |
| `extra` | default `` | Module argument |

## Enumerate before running

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-shares execute
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-sessions execute
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M inventory execute
```

Module check: correlate `sharpdpapi` prerequisites with its documented target, privilege, service, and artifact requirements.

**Positive evidence:** current user context, privilege level, target process or credential store, and authorized collection scope are established. Positive output must identify the intended target and authorized identity, not merely show that port 445 responds.

**Stop conditions:** Do not run `sharpdpapi` when its documented prerequisite evidence is absent. Also do not run when required privilege or process is absent, protections block safe collection, or credential access is not explicitly authorized.

## Examples

Commands are separated by operator workflow and conditional behavior.

### Generate workflow

```bash
killshot generate -M sharpdpapi
```

### Execute workflow

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M sharpdpapi execute --confirm-sensitive sharpdpapi
```

## Evidence

- See [Privilege-Escalation Enumeration](../../windows/privesc-enumeration.md) and the authorized walkthrough evidence referenced there.

## Cleanup

Killshot retains sanitized local evidence and removes transient target artifacts it owns. Detached modules intentionally outlive the launcher and require explicit tunnel/process teardown. Mutating directory, certificate, GPO, or lab-setup modules require their documented inverse/reset operation.
