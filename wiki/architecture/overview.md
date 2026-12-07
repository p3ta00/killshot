# Architecture

Killshot is not a textual or behavioral clone of NetExec. The boundary is deliberate:

1. **NetExec-compatible substrate:** target parsing, protocol authentication, databases, native connection objects, and stock module lifecycle.
2. **Killshot orchestration:** module schema, safety confirmation, generation, transfer, execution providers, timeout handling, evidence, and cleanup.
3. **Killshot runner:** Windows CMD/PowerShell output is captured through a temporary target-side transport file because transient WMI output retrieval was unreliable in the lab. Killshot reads it, prints the complete result, and removes the temporary file; persistent local text output requires `-o FILE`.
4. **Native protocol paths:** LDAP, SMB APIs, MSSQL queries, WMI, registry, coercion primitives, and stock modules retain native protocol objects rather than being forced through a generic process launcher.
