# command

> **Status — Live-validated:** Killshot runner-backed command execution with stdout/stderr capture

## Synopsis

Killshot runner-backed command execution with stdout/stderr capture

## What it does

`command` performs a host inspection or command operation: Killshot runner-backed command execution with stdout/stderr capture. The `command` route supports `generate, execute` and binds to Command.

## Why and when to use it

Use it early to establish host context and collect the specific read-only result before selecting a narrower privilege, credential, or lateral-movement workflow. The page's exact commands keep the `command` workflow parser-valid and auditable.

## How Killshot runs it

Killshot resolves `command`, renders its implementation-backed arguments, and uses the authenticated provider named by the command. Generate-only actions create a local artifact; execute actions stage and invoke it or call the native client route. Killshot captures provider output and requires a meaningful module result rather than treating exit code zero alone as success.

## Prerequisites and permissions

Provide credentials accepted by one of the documented protocols and the target rights required for: killshot runner-backed command execution with stdout/stderr capture. Module values are `shell`, `command`, `result_file`. No extra sensitive-confirmation gate is declared by this module schema.

## Successful output and artifacts

Success for `command` means the provider returns evidence consistent with this purpose: killshot runner-backed command execution with stdout/stderr capture. The target capture file `C:\Windows\Temp\killshot-command.txt` is printed by default and then removed. Generated files remain local until execute; captured output and status become sanitized local evidence rather than an invented generic success message.

## Important options and modes

Important modes are the declared `generate, execute` actions. The implementation schema for `command` exposes `shell`, `command`, `result_file`; the Module Options table below gives defaults, required values, secret handling, and the exact tool binding `Command`.

## Safety and cleanup

Limit `command` to authorized targets and inspect its exact command before execution. Killshot removes transient target artifacts it owns; preserve only required sanitized evidence. Mutating, detached, transfer, and sensitive modes still require their module-specific rollback or teardown.

## Usage

See [Examples](#examples) for the complete set of parser-validated literal commands for this built-in module.

## Supported Protocols

smb, winrm, ssh

## Actions

- **Actions:** `generate, execute`
- **Tool binding:** `Command`
- **Safety:** No extra sensitive confirmation is declared by the module schema.
- **Execution behavior:** Internal target capture file: `C:\Windows\Temp\killshot-command.txt`; its contents are printed by default and the remote file is removed.

## Module Options

| Variable | Requirement | Meaning |
|---|---|---|
| `shell` | default `cmd` | Command interpreter: cmd or powershell |
| `command` | required | Command text to execute and capture |
| `result_file` | default `C:\Windows\Temp\killshot-command.txt` | Remote output file |

## Enumerate before running

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-shares execute
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M inventory execute
```

Module check: correlate `command` prerequisites with its documented target, privilege, service, and artifact requirements.

**Positive evidence:** OS/build, current user context, service availability, and an authorized execution route are established. Positive output must identify the intended target and authorized identity, not merely show that port 445 responds.

**Stop conditions:** Do not run `command` when its documented prerequisite evidence is absent. Also do not run when administrative execution is not authorized, service viability is unknown, or the host identity differs from scope.

## Examples

Commands are separated by operator workflow and conditional behavior.

### Generate workflow

```bash
killshot generate -M command --set command='whoami /all'
```

### Execute workflow

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M command execute --set command='whoami /all'
```

## Evidence

- See [Command Execution](../../windows/command-execution.md) and `results/goad/runner-summary.json`.

## Cleanup

Killshot retains sanitized local evidence and removes transient target artifacts it owns. Detached modules intentionally outlive the launcher and require explicit tunnel/process teardown. Mutating directory, certificate, GPO, or lab-setup modules require their documented inverse/reset operation.
