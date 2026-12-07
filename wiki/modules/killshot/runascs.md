# runascs

> **Status — Built / not independently live-validated:** Runas with creds — no interactive session needed

## Synopsis

Runas with creds — no interactive session needed

## What it does

`runascs` performs a sensitive credential, identity, or configuration operation: Runas with creds — no interactive session needed. The `runascs` route supports `generate, execute` and binds to RunasCs.

## Why and when to use it

Use it only when the named credential, ticket, policy, or directory objective is in scope and retained output can be protected as sensitive evidence. The page's exact commands keep the `runascs` workflow parser-valid and auditable.

## How Killshot runs it

Killshot resolves `runascs`, renders its implementation-backed arguments, and uses the authenticated provider named by the command. Generate-only actions create a local artifact; execute actions stage and invoke it or call the native client route. Killshot captures provider output and requires a meaningful module result rather than treating exit code zero alone as success.

## Prerequisites and permissions

Provide credentials accepted by one of the documented protocols and the target rights required for: runas with creds — no interactive session needed. Module values are `username`, `password`, `command`, `extra`. Execution is gated by `--confirm-sensitive runascs`.

## Successful output and artifacts

Success for `runascs` means the provider returns evidence consistent with this purpose: runas with creds — no interactive session needed. Generated files remain local until execute; captured output and status become sanitized local evidence rather than an invented generic success message.

## Important options and modes

Important modes are the declared `generate, execute` actions. The implementation schema for `runascs` exposes `username`, `password`, `command`, `extra`; the Module Options table below gives defaults, required values, secret handling, and the exact tool binding `RunasCs`.

## Safety and cleanup

Limit `runascs` to authorized targets and inspect its exact command before execution. Killshot removes transient target artifacts it owns; preserve only required sanitized evidence. Mutating, detached, transfer, and sensitive modes still require their module-specific rollback or teardown.

## Usage

See [Examples](#examples) for the complete set of parser-validated literal commands for this built-in module.

## Supported Protocols

smb, winrm, ssh

## Actions

- **Actions:** `generate, execute`
- **Tool binding:** `RunasCs`
- **Safety:** Exact `--confirm-sensitive runascs` required for execution.
- **Execution behavior:** Captured output or a module-specific result is required; exit code zero alone is insufficient.

## Module Options

| Variable | Requirement | Meaning |
|---|---|---|
| `username` | required | Module argument |
| `password` | required; secret | Module argument |
| `command` | required | Module argument |
| `extra` | default `` | Module argument |

## Enumerate before running

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-shares execute
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M inventory execute
```

Module check: correlate `runascs` prerequisites with its documented target, privilege, service, and artifact requirements.

**Positive evidence:** OS/build, current user context, service availability, and an authorized execution route are established. Positive output must identify the intended target and authorized identity, not merely show that port 445 responds.

**Stop conditions:** Do not run `runascs` when its documented prerequisite evidence is absent. Also do not run when administrative execution is not authorized, service viability is unknown, or the host identity differs from scope.

## Examples

Commands are separated by operator workflow and conditional behavior.

### Generate workflow

```bash
killshot generate -M runascs --set username=operator --set password='ExampleRunasPassword1!' --set command='whoami /all'
```

### Execute workflow

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M runascs execute --set username=operator --set password='ExampleRunasPassword1!' --set command='whoami /all' --confirm-sensitive runascs
```

## Evidence

- No module-named retained evidence file was found; rely on the status above and validation reports.

## Cleanup

Killshot retains sanitized local evidence and removes transient target artifacts it owns. Detached modules intentionally outlive the launcher and require explicit tunnel/process teardown. Mutating directory, certificate, GPO, or lab-setup modules require their documented inverse/reset operation.
