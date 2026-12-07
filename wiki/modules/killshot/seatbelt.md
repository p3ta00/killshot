# seatbelt

> **Status — Live-validated:** Host survey / privesc checks

## Synopsis

Host survey / privesc checks

## What it does

`seatbelt` performs a host inspection or command operation: Host survey / privesc checks. The `seatbelt` route supports `generate, execute` and binds to Seatbelt.

## Why and when to use it

Use it early to establish host context and collect the specific read-only result before selecting a narrower privilege, credential, or lateral-movement workflow. The page's exact commands keep the `seatbelt` workflow parser-valid and auditable.

## How Killshot runs it

Killshot resolves `seatbelt`, renders its implementation-backed arguments, and uses the authenticated provider named by the command. Generate-only actions create a local artifact; execute actions stage and invoke it or call the native client route. Killshot captures provider output and requires a meaningful module result rather than treating exit code zero alone as success.

## Prerequisites and permissions

Provide credentials accepted by one of the documented protocols and the target rights required for: host survey / privesc checks. Module values are `group`, `extra`. No extra sensitive-confirmation gate is declared by this module schema.

## Successful output and artifacts

Success for `seatbelt` means the provider returns evidence consistent with this purpose: host survey / privesc checks. Generated files remain local until execute; captured output and status become sanitized local evidence rather than an invented generic success message.

## Important options and modes

Important modes are the declared `generate, execute` actions. The implementation schema for `seatbelt` exposes `group`, `extra`; the Module Options table below gives defaults, required values, secret handling, and the exact tool binding `Seatbelt`.

## Safety and cleanup

Limit `seatbelt` to authorized targets and inspect its exact command before execution. Killshot removes transient target artifacts it owns; preserve only required sanitized evidence. Mutating, detached, transfer, and sensitive modes still require their module-specific rollback or teardown.

## Usage

See [Examples](#examples) for the complete set of parser-validated literal commands for this built-in module.

## Supported Protocols

smb, winrm, ssh

## Actions

- **Actions:** `generate, execute`
- **Tool binding:** `Seatbelt`
- **Safety:** No extra sensitive confirmation is declared by the module schema.
- **Execution behavior:** Captured output or a module-specific result is required; exit code zero alone is insufficient.

## Module Options

| Variable | Requirement | Meaning |
|---|---|---|
| `group` | default `all` | Seatbelt command group |
| `extra` | default `-full` | Module argument |

## Enumerate before running

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-shares execute
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M inventory execute
```

Module check: correlate `seatbelt` prerequisites with its documented target, privilege, service, and artifact requirements.

**Positive evidence:** OS/build, current privileges, token rights, and required service viability match the tool prerequisites. Positive output must identify the intended target and authorized identity, not merely show that port 445 responds.

**Stop conditions:** Do not run `seatbelt` when its documented prerequisite evidence is absent. Also do not run when the relevant privilege or service is absent, the OS/build is incompatible, or escalation testing is out of scope.

## Examples

Commands are separated by operator workflow and conditional behavior.

### Generate workflow

```bash
killshot generate -M seatbelt
```

### Execute workflow

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M seatbelt execute
```

## Evidence

- See [Privilege-Escalation Enumeration](../../windows/privesc-enumeration.md) and the authorized walkthrough evidence referenced there.

## Cleanup

Killshot retains sanitized local evidence and removes transient target artifacts it owns. Detached modules intentionally outlive the launcher and require explicit tunnel/process teardown. Mutating directory, certificate, GPO, or lab-setup modules require their documented inverse/reset operation.
