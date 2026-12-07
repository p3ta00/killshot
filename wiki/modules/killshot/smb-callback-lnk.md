# smb-callback-lnk

> **Status — Built / not independently live-validated:** Upload a benign one-shot TCP callback shortcut to an authorized writable SMB share.

## Synopsis

Upload a benign one-shot TCP callback shortcut to an authorized writable SMB share.

## What it does

`smb-callback-lnk` performs a authenticated SMB share/RPC operation: Upload a benign one-shot TCP callback shortcut to an authorized writable SMB share. The `smb-callback-lnk` route supports `execute` and binds to Killshot's protocol client.

## Why and when to use it

Use it after authentication to answer the specific file, share, session, process, transfer, or callback question in its description without starting a general-purpose remote shell. The page's exact commands keep the `smb-callback-lnk` workflow parser-valid and auditable.

## How Killshot runs it

Killshot resolves `smb-callback-lnk`, renders its implementation-backed arguments, and uses the authenticated provider named by the command. Generate-only actions create a local artifact; execute actions stage and invoke it or call the native client route. Killshot captures provider output and requires a meaningful module result rather than treating exit code zero alone as success.

## Prerequisites and permissions

Provide credentials accepted by one of the documented protocols and the target rights required for: upload a benign one-shot tcp callback shortcut to an authorized writable smb share. Module values are no module-specific values. No extra sensitive-confirmation gate is declared by this module schema.

## Successful output and artifacts

Success for `smb-callback-lnk` means the provider returns evidence consistent with this purpose: upload a benign one-shot tcp callback shortcut to an authorized writable smb share. Generated files remain local until execute; captured output and status become sanitized local evidence rather than an invented generic success message.

## Important options and modes

Important modes are the declared `execute` actions. The implementation schema for `smb-callback-lnk` exposes no module-specific values; the Module Options table below gives defaults, required values, secret handling, and the exact tool binding `Killshot's protocol client`.

## Safety and cleanup

Limit `smb-callback-lnk` to authorized targets and inspect its exact command before execution. Killshot removes transient target artifacts it owns; preserve only required sanitized evidence. Mutating, detached, transfer, and sensitive modes still require their module-specific rollback or teardown.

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

## Enumerate before running

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-shares execute
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-dir execute --set share=SYSVOL --set folder=.
```

Module check: correlate `smb-callback-lnk` prerequisites with its documented target, privilege, service, and artifact requirements.

**Positive evidence:** authorized write access, callback routing, listener reachability, and cleanup ownership are validated. Positive output must identify the intended target and authorized identity, not merely show that port 445 responds.

**Stop conditions:** Do not run `smb-callback-lnk` when its documented prerequisite evidence is absent. Also do not run when write access or callback routing is unproven, the listener is not controlled, or cleanup cannot be guaranteed.

## Examples

Commands are separated by operator workflow and conditional behavior.

### Execute workflow

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-callback-lnk execute --set share=Public --set callback=192.0.2.20
```

### URL callback canary

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-callback-lnk execute --set share=Public --set url=http://192.0.2.20/canary --set name=callback-canary
```

## Evidence

- No module-named retained evidence file was found; rely on the status above and validation reports.

## Cleanup

Killshot retains sanitized local evidence and removes transient target artifacts it owns. Detached modules intentionally outlive the launcher and require explicit tunnel/process teardown. Mutating directory, certificate, GPO, or lab-setup modules require their documented inverse/reset operation.
