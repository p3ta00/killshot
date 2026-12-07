# winpeas

> **Status — Built / not independently live-validated:** Windows privilege escalation scanner

## Synopsis

Windows privilege escalation scanner

## What it does

`winpeas` performs a host inspection or command operation: Windows privilege escalation scanner. The `winpeas` route supports `generate, execute` and binds to winPEAS.

## Why and when to use it

Use it early to establish host context and collect the specific read-only result before selecting a narrower privilege, credential, or lateral-movement workflow. The page's exact commands keep the `winpeas` workflow parser-valid and auditable.

## How Killshot runs it

Killshot resolves `winpeas`, renders its implementation-backed arguments, and uses the authenticated provider named by the command. Generate-only actions create a local artifact; execute actions stage and invoke it or call the native client route. Killshot captures provider output and requires a meaningful module result rather than treating exit code zero alone as success.

## Prerequisites and permissions

Provide credentials accepted by one of the documented protocols and the target rights required for: windows privilege escalation scanner. Module values are `args`. No extra sensitive-confirmation gate is declared by this module schema.

## Successful output and artifacts

Success for `winpeas` means the provider returns evidence consistent with this purpose: windows privilege escalation scanner. Generated files remain local until execute; captured output and status become sanitized local evidence rather than an invented generic success message.

## Important options and modes

Important modes are the declared `generate, execute` actions. The implementation schema for `winpeas` exposes `args`; the Module Options table below gives defaults, required values, secret handling, and the exact tool binding `winPEAS`.

## Safety and cleanup

Limit `winpeas` to authorized targets and inspect its exact command before execution. Killshot removes transient target artifacts it owns; preserve only required sanitized evidence. Mutating, detached, transfer, and sensitive modes still require their module-specific rollback or teardown.

## Usage

See [Examples](#examples) for the complete set of parser-validated literal commands for this built-in module.

## Supported Protocols

smb, winrm, ssh

## Actions

- **Actions:** `generate, execute`
- **Tool binding:** `winPEAS`
- **Safety:** No extra sensitive confirmation is declared by the module schema.
- **Execution behavior:** Captured output or a module-specific result is required; exit code zero alone is insufficient.

## Module Options

| Variable | Requirement | Meaning |
|---|---|---|
| `args` | default `` | Module argument |

## Enumerate before running

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-shares execute
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M inventory execute
```

Module check: correlate `winpeas` prerequisites with its documented target, privilege, service, and artifact requirements.

**Positive evidence:** OS/build, current privileges, token rights, and required service viability match the tool prerequisites. Positive output must identify the intended target and authorized identity, not merely show that port 445 responds.

**Stop conditions:** Do not run `winpeas` when its documented prerequisite evidence is absent. Also do not run when the relevant privilege or service is absent, the OS/build is incompatible, or escalation testing is out of scope.

## Examples

Commands are separated by operator workflow and conditional behavior.

### Generate workflow

```bash
killshot generate -M winpeas
```

### Execute workflow

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M winpeas execute
```

## Evidence

- No module-named retained evidence file was found; rely on the status above and validation reports.

## Cleanup

Killshot retains sanitized local evidence and removes transient target artifacts it owns. Detached modules intentionally outlive the launcher and require explicit tunnel/process teardown. Mutating directory, certificate, GPO, or lab-setup modules require their documented inverse/reset operation.
