# Coverage Dashboard

This dashboard defines what **100% documented Killshot coverage** means for the current repository revision. Documentation coverage does not turn an environment-blocked feature into a live-validated feature.

## Inventory coverage

| Surface | Discovered | Individual pages / dedicated coverage | Coverage |
|---|---:|---:|---:|
| Operator-facing Killshot modules | 60 | 60 | 100% |
| Tool-module schemas | 20 | 20 within the operator module pages | 100% |
| Operational potato modules | 8 | 8 plus the consolidated Potato workflow | 100% |
| Installed compatibility modules | 125 | 125 | 100% |
| Runner implementations | 5 | 5 in Generated Artifacts | 100% |
| Execution providers | 4 primary paths | Command, PowerShell, SSH/native, injected-provider | 100% |
| Tunneling integrations | 2 | Ligolo and Chisel | 100% |
| C2 integration | 1 | Sliver generation, delivery, session gate, evidence, cleanup | 100% |

## Module trees

- [All operator-facing Killshot modules](modules/killshot/index.md)
- [All installed compatibility modules](modules/native/index.md)
- [Module catalog boundaries](modules/catalog-boundaries.md)
- [Generated runners, stagers, and artifacts](architecture/generated-artifacts.md)
- [Execution providers](architecture/providers.md)
- [Evidence and cleanup](architecture/evidence-and-cleanup.md)

## Deliberate implementation boundaries

| Boundary | Documentation treatment |
|---|---|
| Native protocol substrate | Stock modules requiring LDAP, SMB, MSSQL, WMI, registry, share, coercion, or connection objects remain native and each has a compatibility page. |
| TUI-only surface | `situational-awareness` is documented as TUI-only rather than misrepresented as a protocol CLI module. |
| Legacy stranded generator | `RemotePotato0` is documented on the Potato page as generator-only and is not counted among the eight operational potato modules. |
| External dependencies | Ligolo proxy and Sliver server are identified as dependencies; the operator-facing workflow remains Killshot. |
| Environment-specific products | SCCM, Veeam, Entra Connect, Hyper-V, Wi-Fi, vulnerable CVE targets, and similar roles are marked blocked when genuine capability is absent. |

## Quality gates

A page is not allowed to claim success from process launch or exit code alone. Live status requires captured output, an evidence file, a downloaded result, a verified connection/session, or another explicit completion artifact. Generated pages are checked for links, fences, credentials, legacy wrapper commands, manual Ligolo proxy commands, and one-page-per-module coverage.
