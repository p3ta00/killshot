# canary

> **Status — Built / not independently live-validated:** Benign transfer/execution canary with a unique verification token.

## Synopsis

Benign transfer/execution canary with a unique verification token.

## What it does

Canary is a benign end-to-end transfer and execution check. Each generated Windows `.cmd` or Linux `.sh` artifact prints a fresh `KILLSHOT_CANARY_<random>` unique token; generation writes the artifact to local output and does not contact a target.

## Why and when to use it

Use Canary before Sliver, tool delivery, or a longer collection run to isolate basic staging and remote execution failures cheaply. A callback-enabled run also checks that the target can open the requested outbound TCP route to the operator listener.

## How Killshot runs it

`generate` creates the platform script and reports its local output path. `execute` stages that script through the selected SMB, WinRM, or SSH provider, runs it, verifies the exact unique token in captured output, and cleans up the target-side script it created.

## Prerequisites and permissions

Generation needs only a writable local output directory. Execution needs valid target authentication, a working Killshot execution provider, permission to write and run the transient script, and—when `callback` is set—a reachable listener address and allowed outbound TCP port.

## Successful output and artifacts

Success reports the generated local artifact and token; execute succeeds only when captured target output contains that run's exact token. Callback mode additionally reports a connection on the chosen listener port, demonstrating the tested outbound TCP path.

## Important options and modes

Run `killshot generate -M canary` for default local generation; run `killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M canary execute` for transfer/execution; run `killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M canary execute --set callback=192.0.2.20 --set port=4444` to validate outbound TCP routing. `port` belongs with `callback`.

## Safety and cleanup

The script is intentionally benign and Killshot removes the staged target artifact after execute. It does not prove privilege escalation, credential access, EDR bypass, payload survivability, Sliver C2 registration, or reachability on any address/port other than the exact callback route tested.

## Usage

See [Examples](#examples) for the complete set of parser-validated literal commands for this built-in module.

## Supported Protocols

smb, winrm, ssh

## Actions

- **Actions:** `generate, execute`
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

Callback profile: validate authorized write access, callback routing, listener ownership, and deterministic cleanup.

**Positive evidence:** authorized write access, callback routing, listener reachability, and cleanup ownership are validated. Positive output must identify the intended target and authorized identity, not merely show that port 445 responds.

**Stop conditions:** Do not run if write access or routing is unproven, or callback infrastructure is not controlled. Also do not run when write access or callback routing is unproven, the listener is not controlled, or cleanup cannot be guaranteed.

## Examples

Commands are separated by operator workflow and conditional behavior.

### Generate workflow

```bash
killshot generate -M canary
```

### Execute workflow

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M canary execute
```

## Evidence

- No module-named retained evidence file was found; rely on the status above and validation reports.

## Cleanup

Killshot retains sanitized local evidence and removes transient target artifacts it owns. Detached modules intentionally outlive the launcher and require explicit tunnel/process teardown. Mutating directory, certificate, GPO, or lab-setup modules require their documented inverse/reset operation.
