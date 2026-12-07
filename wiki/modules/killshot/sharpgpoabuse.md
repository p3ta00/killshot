# sharpgpoabuse

> **Status — Built / not independently live-validated:** GPO-based lateral movement / persistence

## Synopsis

GPO-based lateral movement / persistence

## What it does

`sharpgpoabuse` performs a sensitive credential, identity, or configuration operation: GPO-based lateral movement / persistence. The `sharpgpoabuse` route supports `generate, execute` and binds to SharpGPOAbuse.

## Why and when to use it

Use it only when the named credential, ticket, policy, or directory objective is in scope and retained output can be protected as sensitive evidence. The page's exact commands keep the `sharpgpoabuse` workflow parser-valid and auditable.

## How Killshot runs it

Killshot resolves `sharpgpoabuse`, renders its implementation-backed arguments, and uses the authenticated provider named by the command. Generate-only actions create a local artifact; execute actions stage and invoke it or call the native client route. Killshot captures provider output and requires a meaningful module result rather than treating exit code zero alone as success.

## Prerequisites and permissions

Provide credentials accepted by one of the documented protocols and the target rights required for: gpo-based lateral movement / persistence. Module values are `args`. Execution is gated by `--confirm-sensitive sharpgpoabuse`.

## Successful output and artifacts

Success for `sharpgpoabuse` means the provider returns evidence consistent with this purpose: gpo-based lateral movement / persistence. Generated files remain local until execute; captured output and status become sanitized local evidence rather than an invented generic success message.

## Important options and modes

Important modes are the declared `generate, execute` actions. The implementation schema for `sharpgpoabuse` exposes `args`; the Module Options table below gives defaults, required values, secret handling, and the exact tool binding `SharpGPOAbuse`.

## Safety and cleanup

Limit `sharpgpoabuse` to authorized targets and inspect its exact command before execution. Killshot removes transient target artifacts it owns; preserve only required sanitized evidence. Mutating, detached, transfer, and sensitive modes still require their module-specific rollback or teardown.

## Usage

See [Examples](#examples) for the complete set of parser-validated literal commands for this built-in module.

## Supported Protocols

smb, winrm, ssh

## Actions

- **Actions:** `generate, execute`
- **Tool binding:** `SharpGPOAbuse`
- **Safety:** Exact `--confirm-sensitive sharpgpoabuse` required for execution.
- **Execution behavior:** Captured output or a module-specific result is required; exit code zero alone is insufficient.

## Module Options

| Variable | Requirement | Meaning |
|---|---|---|
| `args` | required | SharpGPOAbuse arguments |

## Enumerate before running

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-shares execute
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-sessions execute
```

Module check: correlate `sharpgpoabuse` prerequisites with its documented target, privilege, service, and artifact requirements.

**Positive evidence:** domain identity, directory reachability, and the exact account or AD object permission are confirmed. Positive output must identify the intended target and authorized identity, not merely show that port 445 responds.

**Stop conditions:** Do not run `sharpgpoabuse` when its documented prerequisite evidence is absent. Also do not run when the domain context is absent, object rights are unverified, or the mutation lacks explicit authorization.

## Examples

Commands are separated by operator workflow and conditional behavior.

### Generate workflow

```bash
killshot generate -M sharpgpoabuse --set args='--help'
```

### Execute workflow

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M sharpgpoabuse execute --set args='--help' --confirm-sensitive sharpgpoabuse
```

## Evidence

- No module-named retained evidence file was found; rely on the status above and validation reports.

## Cleanup

Killshot retains sanitized local evidence and removes transient target artifacts it owns. Detached modules intentionally outlive the launcher and require explicit tunnel/process teardown. Mutating directory, certificate, GPO, or lab-setup modules require their documented inverse/reset operation.
