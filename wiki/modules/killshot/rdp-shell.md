# rdp-shell

> **Status — Built / not independently live-validated:** Launch an authorized RDP alternate shell through Killshot/FreeRDP.

## Synopsis

Launch an authorized RDP alternate shell through Killshot/FreeRDP.

## What it does

`rdp-shell` performs a Killshot-managed tool operation: Launch an authorized RDP alternate shell through Killshot/FreeRDP. The `rdp-shell` route supports `execute` and binds to Killshot's protocol client.

## Why and when to use it

Use it when this module's stated result directly answers the authorized objective; its bounded route is preferable to an untracked ad-hoc command. The page's exact commands keep the `rdp-shell` workflow parser-valid and auditable.

## How Killshot runs it

Killshot resolves `rdp-shell`, renders its implementation-backed arguments, and uses the authenticated provider named by the command. Generate-only actions create a local artifact; execute actions stage and invoke it or call the native client route. Killshot captures provider output and requires a meaningful module result rather than treating exit code zero alone as success.

## Prerequisites and permissions

Provide credentials accepted by one of the documented protocols and the target rights required for: launch an authorized rdp alternate shell through killshot/freerdp. Module values are no module-specific values. No extra sensitive-confirmation gate is declared by this module schema.

## Successful output and artifacts

Success for `rdp-shell` means the provider returns evidence consistent with this purpose: launch an authorized rdp alternate shell through killshot/freerdp. Generated files remain local until execute; captured output and status become sanitized local evidence rather than an invented generic success message.

## Important options and modes

Important modes are the declared `execute` actions. The implementation schema for `rdp-shell` exposes no module-specific values; the Module Options table below gives defaults, required values, secret handling, and the exact tool binding `Killshot's protocol client`.

## Safety and cleanup

Limit `rdp-shell` to authorized targets and inspect its exact command before execution. Killshot removes transient target artifacts it owns; preserve only required sanitized evidence. Mutating, detached, transfer, and sensitive modes still require their module-specific rollback or teardown.

## Usage

See [Examples](#examples) for the complete set of parser-validated literal commands for this built-in module.

## Supported Protocols

smb

## Actions

- **Actions:** `execute`
- **Tool binding:** `built-in/client-side route`
- **Safety:** No extra sensitive confirmation is declared by the module schema.
- **Execution behavior:** Captured output or a module-specific result is required; exit code zero alone is insufficient.

## Module Options

| Variable | Requirement | Meaning |
|---|---|---|
| — | No tool-schema variables | Use module help for built-in arguments |

## Examples

Commands are separated by operator workflow and conditional behavior.

### Execute workflow

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M rdp-shell execute
```

## Evidence

- No module-named retained evidence file was found; rely on the status above and validation reports.

## Cleanup

Killshot retains sanitized local evidence and removes transient target artifacts it owns. Detached modules intentionally outlive the launcher and require explicit tunnel/process teardown. Mutating directory, certificate, GPO, or lab-setup modules require their documented inverse/reset operation.
