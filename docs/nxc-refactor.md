# Killshot × NetExec Refactor

## Decision

Use NetExec as Killshot's transport, protocol, authentication, target-expansion, database, and module runtime instead of reimplementing every NetExec module.

Killshot remains the operator-facing executable and supplies execution backends for generated tools:

```text
killshot CLI
  -> NetExec-compatible parser and target expansion
  -> NetExec protocol/authentication/connection objects
  -> NetExec ModuleLoader and NXCModule lifecycle
  -> Killshot execution adapter
       -> native NetExec execution for stock modules
       -> Killshot runner/stager for Killshot tool modules
       -> evidence recorder and dashboard importer
```

## Compatibility goals

1. Existing `nxc PROTOCOL TARGET ...` syntax works after replacing `nxc` with `killshot`.
2. Every module installed in the active NetExec package is available without a copied catalog entry.
3. `-M MODULE -o KEY=VALUE` is passed to NetExec unchanged.
4. NetExec module hooks (`options`, `on_login`, `on_admin_login`, `on_request`, `on_response`, `on_shutdown`) retain their native lifecycle.
5. NetExec target lists, CIDRs, username/password files, credential IDs, hashes, Kerberos, certificates, proxy options, protocol arguments, and database behavior remain native.
6. Killshot-specific modules use a separate execution-provider interface rather than patching NetExec modules.
7. Every operation records target, identity label, transport, module, options, timestamps, exit state, sanitized output, and loot paths.

## Execution provider interface

```python
class ExecutionProvider(Protocol):
    def preflight(self, context, connection, request): ...
    def stage(self, context, connection, artifact): ...
    def execute(self, context, connection, request): ...
    def collect(self, context, connection, request): ...
    def cleanup(self, context, connection, request): ...
```

Providers:

- `NetExecProvider`: stock NetExec module behavior.
- `KillshotRunnerProvider`: generated Killshot runner executables.
- `KillshotStagerProvider`: HTTP/SMB/redirected-drive artifact staging.
- `CollectorProvider`: PrivescCheck and Invoke-ADEnum with observable completion artifacts.

## Migration slices

1. Dynamic NetExec-module passthrough (implemented): unknown Killshot modules route to `nxc -M` with `--set` translated to `-o`.
2. Module discovery and native `--options` help from NetExec's ModuleLoader.
3. NXC parser compatibility for multiple targets and credential sources.
4. In-process protocol/connection reuse instead of spawning `nxc` twice.
5. Execution-provider hooks for Killshot runners and stagers.
6. Unified evidence, loot, cleanup, and dashboard events.
7. Deprecate duplicate Killshot wrappers where native NetExec already implements the operation.

## Safety and evidence rules

- Never print passwords, hashes, private keys, cookies, or module secrets.
- Preserve NetExec warnings and exit status.
- Label implementation as built, live-validated, or blocked.
- Keep raw evidence separate by engagement and target.
- Do not silently treat module launch as successful execution; require an observable result or completion artifact.
