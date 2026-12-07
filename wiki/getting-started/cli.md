# CLI and Module Help

> **Status — Built:** The current catalog exposes 60 modules.
**Command**

```bash
killshot -M help
```

**Observed result**

```text
Killshot modules
  inventory             execute              Read-only host identity, OS, network, and privilege inventory.
  sharpup               generate, execute    Privilege escalation checks
  adsearch              generate, execute    Targeted LDAP queries
  ligolo-agent          generate, execute    Ligolo-ng tunneling agent
  godpotato             generate, execute    SeImpersonate -> SYSTEM via RPC
  ...
Use: killshot -M <module> help
```

Use module help before execution:

```bash
killshot -M godpotato help
killshot -M ligolo-agent help
killshot -M adsearch help
```
