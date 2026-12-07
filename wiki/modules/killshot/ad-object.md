# ad-object

> **Status — Built / not independently live-validated:** Read, set, or delete selected AD object attributes through Killshot/BloodyAD.

## Synopsis

Read, set, or delete selected AD object attributes through Killshot/BloodyAD.

## What it does

`ad-object` performs a directory, Kerberos, or certificate-service operation: Read, set, or delete selected AD object attributes through Killshot/BloodyAD. The `ad-object` route supports `execute` and binds to Killshot's protocol client.

## Why and when to use it

Use it when the authorized objective matches this narrowly scoped AD operation; begin with read-only discovery and use write modes only after the affected object and rollback are understood. The page's exact commands keep the `ad-object` workflow parser-valid and auditable.

## How Killshot runs it

Killshot resolves `ad-object`, renders its implementation-backed arguments, and uses the authenticated provider named by the command. Generate-only actions create a local artifact; execute actions stage and invoke it or call the native client route. Killshot captures provider output and requires a meaningful module result rather than treating exit code zero alone as success.

## Prerequisites and permissions

Provide credentials accepted by one of the documented protocols and the target rights required for: read, set, or delete selected ad object attributes through killshot/bloodyad. Module values are no module-specific values. No extra sensitive-confirmation gate is declared by this module schema.

## Successful output and artifacts

Success for `ad-object` means the provider returns evidence consistent with this purpose: read, set, or delete selected ad object attributes through killshot/bloodyad. Generated files remain local until execute; captured output and status become sanitized local evidence rather than an invented generic success message.

## Important options and modes

Important modes are the declared `execute` actions. The implementation schema for `ad-object` exposes no module-specific values; the Module Options table below gives defaults, required values, secret handling, and the exact tool binding `Killshot's protocol client`.

## Safety and cleanup

Limit `ad-object` to authorized targets and inspect its exact command before execution. Killshot removes transient target artifacts it owns; preserve only required sanitized evidence. Mutating, detached, transfer, and sensitive modes still require their module-specific rollback or teardown.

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
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -d LAB.EXAMPLE -M ad-object execute --set target=svc_web
```

### Read mode

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -d LAB.EXAMPLE -M ad-object execute --set target=svc_web --set mode=read
```

### Children mode

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -d LAB.EXAMPLE -M ad-object execute --set target=svc_web --set mode=children --set otype=user --set direct=true
```

### Set mode

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -d LAB.EXAMPLE -M ad-object execute --set target=svc_web --set mode=set --set attr=description --set value='authorized lab test'
```

### Delete mode

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -d LAB.EXAMPLE -M ad-object execute --set target=svc_web --set mode=delete --set attr=description
```

## Evidence

- No module-named retained evidence file was found; rely on the status above and validation reports.

## Cleanup

Killshot retains sanitized local evidence and removes transient target artifacts it owns. Detached modules intentionally outlive the launcher and require explicit tunnel/process teardown. Mutating directory, certificate, GPO, or lab-setup modules require their documented inverse/reset operation.
