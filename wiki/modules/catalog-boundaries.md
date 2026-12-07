# Catalog Boundaries

Killshot currently has several overlapping catalogs:

| Catalog | Count / scope |
|---|---|
| Protocol CLI/help | 50 operational modules |
| Tool JSON | 28 tool modules: 20 ordinary tools plus 8 potatoes |
| TUI/Ops | Four module definitions, including TUI-only `situational-awareness` |
| Installed NXC passthrough | 125 classified modules |

Known inconsistencies:

- `RemotePotato0` exists only in the legacy potato generator.
- `situational-awareness` exists only in the TUI definition.
- `remote_execute=True` is too broad for client-side BloodHound, BloodyAD, Certipy, FreeRDP, and Impacket integrations.
- The production `ExecutionProvider` abstraction has one concrete implementation, `NetExecProvider`; direct WinRM, SSH, FreeRDP, and client-side integrations bypass it.
- Ordinary text evidence is not yet accompanied by a uniform per-run JSON manifest.

These are documented limitations, not hidden behind a single misleading “supported” label.
