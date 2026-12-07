# rubeus

> **Status — Built / not independently live-validated:** Kerberos abuse toolkit

## Synopsis

Kerberos abuse toolkit

## What it does

Rubeus inspects and operates on Windows Kerberos tickets. Killshot's default `command` is `triage`, which inventories ticket caches associated with accessible logon sessions; operators may supply another Rubeus command and additional arguments explicitly.

## Why and when to use it

Use the default triage mode to establish which Kerberos tickets and logon-session caches are visible before choosing a ticket-specific authorized workflow. This is more informative than treating Rubeus as a generic toolkit with no execution context.

## How Killshot runs it

Killshot generates the configured Rubeus artifact, stages it to the Windows target through the selected provider, invokes `triage` by default (or the requested `command` plus `extra`), captures output, and applies the normal transient-artifact cleanup boundary.

## Prerequisites and permissions

The target must be Windows and the supplied identity must be able to execute the staged binary. Ticket visibility depends on the token and logon session running Rubeus; inspecting caches outside that context can require elevated rights. Execute requires `--confirm-sensitive rubeus`.

## Successful output and artifacts

A successful default run prints Kerberos ticket-cache and logon-session triage records, such as principal, service, validity, and cache identifiers that Rubeus can access. Generated artifacts are local until execute stages them; output is retained as sanitized Killshot evidence.

## Important options and modes

`command` defaults to `triage`; `extra` passes command-specific Rubeus arguments. `generate` prepares the artifact without target execution. `execute --confirm-sensitive rubeus` crosses the sensitive boundary; use `--tool-args` only when deliberately overriding schema-rendered arguments.

## Safety and cleanup

Ticket material is authentication-sensitive even when triage is read-only. Keep evidence access-controlled, avoid commands that request, inject, purge, or alter tickets unless specifically authorized, and remove operator copies and target artifacts according to the engagement cleanup plan.

## Usage

See [Examples](#examples) for the complete set of parser-validated literal commands for this built-in module.

## Supported Protocols

smb, winrm, ssh

## Actions

- **Actions:** `generate, execute`
- **Tool binding:** `Rubeus`
- **Safety:** Exact `--confirm-sensitive rubeus` required for execution.
- **Execution behavior:** Captured output or a module-specific result is required; exit code zero alone is insufficient.

## Module Options

| Variable | Requirement | Meaning |
|---|---|---|
| `command` | default `triage` | Module argument |
| `extra` | default `` | Module argument |

## Enumerate before running

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-shares execute
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-sessions execute
```

Kerberos profile: confirm domain membership, KDC reachability, clock health, ticket cache, and logon session context.

**Positive evidence:** domain membership, KDC reachability, clock health, and the intended logon-session or ticket context are established. Positive output must identify the intended target and authorized identity, not merely show that port 445 responds.

**Stop conditions:** Do not run if no domain/Kerberos context exists or the intended logon session is not authorized. Also do not run when the target is not domain joined, KDC or time synchronization is unavailable, or the ticket operation is outside scope.

## Examples

Commands are separated by operator workflow and conditional behavior.

### Generate workflow

```bash
killshot generate -M rubeus
```

### Execute workflow

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M rubeus execute --confirm-sensitive rubeus
```

## Evidence

- No module-named retained evidence file was found; rely on the status above and validation reports.

## Cleanup

Killshot retains sanitized local evidence and removes transient target artifacts it owns. Detached modules intentionally outlive the launcher and require explicit tunnel/process teardown. Mutating directory, certificate, GPO, or lab-setup modules require their documented inverse/reset operation.
