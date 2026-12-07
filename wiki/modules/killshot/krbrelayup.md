# krbrelayup

> **Status — Environment-blocked:** Kerberos relay privilege escalation

## Synopsis

Kerberos relay privilege escalation

## What it does

`krbrelayup` performs a sensitive credential, identity, or configuration operation: Kerberos relay privilege escalation. The `krbrelayup` route supports `generate, execute` and binds to KrbRelayUp.

## Why and when to use it

Use it only when the named credential, ticket, policy, or directory objective is in scope and retained output can be protected as sensitive evidence. The page's exact commands keep the `krbrelayup` workflow parser-valid and auditable.

## How Killshot runs it

Killshot resolves `krbrelayup`, renders its implementation-backed arguments, and uses the authenticated provider named by the command. Generate-only actions create a local artifact; execute actions stage and invoke it or call the native client route. Killshot captures provider output and requires a meaningful module result rather than treating exit code zero alone as success.

## Prerequisites and permissions

Provide credentials accepted by one of the documented protocols and the target rights required for: kerberos relay privilege escalation. Module values are `command`, `extra`. Execution is gated by `--confirm-sensitive krbrelayup`.

## Successful output and artifacts

Success for `krbrelayup` means the provider returns evidence consistent with this purpose: kerberos relay privilege escalation. Generated files remain local until execute; captured output and status become sanitized local evidence rather than an invented generic success message.

## Important options and modes

Important modes are the declared `generate, execute` actions. The implementation schema for `krbrelayup` exposes `command`, `extra`; the Module Options table below gives defaults, required values, secret handling, and the exact tool binding `KrbRelayUp`.

## Safety and cleanup

Limit `krbrelayup` to authorized targets and inspect its exact command before execution. Killshot removes transient target artifacts it owns; preserve only required sanitized evidence. Mutating, detached, transfer, and sensitive modes still require their module-specific rollback or teardown.

## Usage

See [Examples](#examples) for the complete set of parser-validated literal commands for this built-in module.

## Supported Protocols

smb, winrm, ssh

## Actions

- **Actions:** `generate, execute`
- **Tool binding:** `KrbRelayUp`
- **Safety:** Exact `--confirm-sensitive krbrelayup` required for execution.
- **Execution behavior:** Captured output or a module-specific result is required; exit code zero alone is insufficient.

## Module Options

| Variable | Requirement | Meaning |
|---|---|---|
| `command` | default `relay` | Module argument |
| `extra` | default `` | Module argument |

## Enumerate before running

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-shares execute
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-sessions execute
```

Module check: correlate `krbrelayup` prerequisites with its documented target, privilege, service, and artifact requirements.

**Positive evidence:** domain membership, KDC reachability, clock health, and the intended logon-session or ticket context are established. Positive output must identify the intended target and authorized identity, not merely show that port 445 responds.

**Stop conditions:** Do not run `krbrelayup` when its documented prerequisite evidence is absent. Also do not run when the target is not domain joined, KDC or time synchronization is unavailable, or the ticket operation is outside scope.

## Examples

Commands are separated by operator workflow and conditional behavior.

### Generate workflow

```bash
killshot generate -M krbrelayup
```

### Execute workflow

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M krbrelayup execute --confirm-sensitive krbrelayup
```

## Evidence

- No module-named retained evidence file was found; rely on the status above and validation reports.

## Cleanup

Killshot retains sanitized local evidence and removes transient target artifacts it owns. Detached modules intentionally outlive the launcher and require explicit tunnel/process teardown. Mutating directory, certificate, GPO, or lab-setup modules require their documented inverse/reset operation.
