# mssql-query

> **Status — Live-validated:** Run an authorized SQL query through Killshot's authenticated MSSQL transport.

## Synopsis

Run an authorized SQL query through Killshot's authenticated MSSQL transport.

## What it does

`mssql-query` performs a Killshot-managed tool operation: Run an authorized SQL query through Killshot's authenticated MSSQL transport. The `mssql-query` route supports `execute` and binds to Killshot's protocol client.

## Why and when to use it

Use it when this module's stated result directly answers the authorized objective; its bounded route is preferable to an untracked ad-hoc command. The page's exact commands keep the `mssql-query` workflow parser-valid and auditable.

## How Killshot runs it

Killshot resolves `mssql-query`, renders its implementation-backed arguments, and uses the authenticated provider named by the command. Generate-only actions create a local artifact; execute actions stage and invoke it or call the native client route. Killshot captures provider output and requires a meaningful module result rather than treating exit code zero alone as success.

## Prerequisites and permissions

Provide credentials accepted by one of the documented protocols and the target rights required for: run an authorized sql query through killshot's authenticated mssql transport. Module values are no module-specific values. No extra sensitive-confirmation gate is declared by this module schema.

## Successful output and artifacts

Success for `mssql-query` means the provider returns evidence consistent with this purpose: run an authorized sql query through killshot's authenticated mssql transport. Generated files remain local until execute; captured output and status become sanitized local evidence rather than an invented generic success message.

## Important options and modes

Important modes are the declared `execute` actions. The implementation schema for `mssql-query` exposes no module-specific values; the Module Options table below gives defaults, required values, secret handling, and the exact tool binding `Killshot's protocol client`.

## Safety and cleanup

Limit `mssql-query` to authorized targets and inspect its exact command before execution. Killshot removes transient target artifacts it owns; preserve only required sanitized evidence. Mutating, detached, transfer, and sensitive modes still require their module-specific rollback or teardown.

## Usage

See [Examples](#examples) for the complete set of parser-validated literal commands for this built-in module.

## Supported Protocols

mssql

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
killshot mssql 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M mssql-query execute
```

## Evidence

- See [MSSQL Operations](../../protocols/mssql.md) and retained linked-server evidence.

## Cleanup

Killshot retains sanitized local evidence and removes transient target artifacts it owns. Detached modules intentionally outlive the launcher and require explicit tunnel/process teardown. Mutating directory, certificate, GPO, or lab-setup modules require their documented inverse/reset operation.
