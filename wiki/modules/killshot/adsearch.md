# adsearch

> **Status — Environment-blocked:** Targeted LDAP queries (faster than SharpHound for single lookups)

## Synopsis

Targeted LDAP queries (faster than SharpHound for single lookups)

## What it does

`adsearch` performs a Killshot-managed tool operation: Targeted LDAP queries (faster than SharpHound for single lookups). The `adsearch` route supports `generate, execute` and binds to ADSearch.

## Why and when to use it

Use it when this module's stated result directly answers the authorized objective; its bounded route is preferable to an untracked ad-hoc command. The page's exact commands keep the `adsearch` workflow parser-valid and auditable.

## How Killshot runs it

Killshot resolves `adsearch`, renders its implementation-backed arguments, and uses the authenticated provider named by the command. Generate-only actions create a local artifact; execute actions stage and invoke it or call the native client route. Killshot captures provider output and requires a meaningful module result rather than treating exit code zero alone as success.

## Prerequisites and permissions

Provide credentials accepted by one of the documented protocols and the target rights required for: targeted ldap queries (faster than sharphound for single lookups). Module values are `filter`, `attributes`, `extra`. No extra sensitive-confirmation gate is declared by this module schema.

## Successful output and artifacts

Success for `adsearch` means the provider returns evidence consistent with this purpose: targeted ldap queries (faster than sharphound for single lookups). Generated files remain local until execute; captured output and status become sanitized local evidence rather than an invented generic success message.

## Important options and modes

Important modes are the declared `generate, execute` actions. The implementation schema for `adsearch` exposes `filter`, `attributes`, `extra`; the Module Options table below gives defaults, required values, secret handling, and the exact tool binding `ADSearch`.

## Safety and cleanup

Limit `adsearch` to authorized targets and inspect its exact command before execution. Killshot removes transient target artifacts it owns; preserve only required sanitized evidence. Mutating, detached, transfer, and sensitive modes still require their module-specific rollback or teardown.

## Usage

See [Examples](#examples) for the complete set of parser-validated literal commands for this built-in module.

## Supported Protocols

smb, winrm, ssh

## Actions

- **Actions:** `generate, execute`
- **Tool binding:** `ADSearch`
- **Safety:** No extra sensitive confirmation is declared by the module schema.
- **Execution behavior:** Captured output or a module-specific result is required; exit code zero alone is insufficient.

## Module Options

| Variable | Requirement | Meaning |
|---|---|---|
| `filter` | default `(objectCategory=user)` | Module argument |
| `attributes` | default `samaccountname,memberof` | Module argument |
| `extra` | default `` | Module argument |

## Enumerate before running

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-shares execute
```

Module check: correlate `adsearch` prerequisites with its documented target, privilege, service, and artifact requirements.

**Positive evidence:** authenticated SMB reachability and the specific inventory surface returned data. Positive output must identify the intended target and authorized identity, not merely show that port 445 responds.

**Stop conditions:** Do not run `adsearch` when its documented prerequisite evidence is absent. Also do not run when authentication fails, the requested inventory source is unavailable, or discovery would exceed scope.

## Examples

Commands are separated by operator workflow and conditional behavior.

### Generate workflow

```bash
killshot generate -M adsearch
```

### Execute workflow

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M adsearch execute
```

## Evidence

- No module-named retained evidence file was found; rely on the status above and validation reports.

## Cleanup

Killshot retains sanitized local evidence and removes transient target artifacts it owns. Detached modules intentionally outlive the launcher and require explicit tunnel/process teardown. Mutating directory, certificate, GPO, or lab-setup modules require their documented inverse/reset operation.
