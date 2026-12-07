# smb-put

> **Status — Built / not independently live-validated:** Upload one authorized lab file to a writable SMB share through Killshot.

## Synopsis

Upload one authorized lab file to a writable SMB share through Killshot.

## What it does

`smb-put` performs a authenticated SMB share/RPC operation: Upload one authorized lab file to a writable SMB share through Killshot. The `smb-put` route supports `execute` and binds to Killshot's protocol client.

## Why and when to use it

Use it after authentication to answer the specific file, share, session, process, transfer, or callback question in its description without starting a general-purpose remote shell. The page's exact commands keep the `smb-put` workflow parser-valid and auditable.

## How Killshot runs it

Killshot resolves `smb-put`, renders its implementation-backed arguments, and uses the authenticated provider named by the command. Generate-only actions create a local artifact; execute actions stage and invoke it or call the native client route. Killshot captures provider output and requires a meaningful module result rather than treating exit code zero alone as success.

## Prerequisites and permissions

Provide credentials accepted by one of the documented protocols and the target rights required for: upload one authorized lab file to a writable smb share through killshot. Module values are no module-specific values. No extra sensitive-confirmation gate is declared by this module schema.

## Successful output and artifacts

Success for `smb-put` means the provider returns evidence consistent with this purpose: upload one authorized lab file to a writable smb share through killshot. Generated files remain local until execute; captured output and status become sanitized local evidence rather than an invented generic success message.

## Important options and modes

Important modes are the declared `execute` actions. The implementation schema for `smb-put` exposes no module-specific values; the Module Options table below gives defaults, required values, secret handling, and the exact tool binding `Killshot's protocol client`.

## Safety and cleanup

Limit `smb-put` to authorized targets and inspect its exact command before execution. Killshot removes transient target artifacts it owns; preserve only required sanitized evidence. Mutating, detached, transfer, and sensitive modes still require their module-specific rollback or teardown.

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

Module check: correlate `smb-put` prerequisites with its documented target, privilege, service, and artifact requirements.

**Positive evidence:** the exact share/path is listed and the identity has the required read permission or write permission. Positive output must identify the intended target and authorized identity, not merely show that port 445 responds.

**Stop conditions:** Do not run `smb-put` when its documented prerequisite evidence is absent. Also do not run when the exact share/path is absent, access is denied, or read access is being mistaken for write access.

## Examples

Commands are separated by operator workflow and conditional behavior.

### Execute workflow

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-put execute --set share=Public --set local='./readme.txt' --set remote='docs\\readme.txt'
```

## Evidence

- No module-named retained evidence file was found; rely on the status above and validation reports.

## Cleanup

Killshot retains sanitized local evidence and removes transient target artifacts it owns. Detached modules intentionally outlive the launcher and require explicit tunnel/process teardown. Mutating directory, certificate, GPO, or lab-setup modules require their documented inverse/reset operation.
