# AD Enumeration

| Module | Path | Purpose | Status |
|---|---|---|---|
| `ldap-users` | Native LDAP | Enumerate domain users | Built and protocol-routed |
| `ldap-module` | Native NXC module | Run an installed low-privilege LDAP module | Live evidence exists for `whoami`, user/group, policy, AD CS, and network modules |
| `adsearch` | Staged Windows tool | Targeted LDAP filters and selected attributes | Built; standalone execution is environment-blocked without a domain |
| `sharphound` | Staged Windows tool | BloodHound graph collection | Executed; standalone target correctly reported no current domain |
| `bloodhound-collect` | Client-side | BloodHound.py collection | Built; requires DNS/domain connectivity |
| `ad-writable` | Client-side BloodyAD | Enumerate writable objects | Built; requires valid domain scope |
| `ad-object` | Client-side BloodyAD | Read selected object attributes | Built |

**Command**

```bash
killshot smb DC -u USER -p '[REDACTED]' -d DOMAIN -M adsearch execute --set filter='(&(objectCategory=user)(servicePrincipalName=*))' --set attributes='cn,samAccountName,servicePrincipalName'
```

**Observed result**

```text
[environment-dependent]
ADSearch returns matching LDAP objects and only the requested attributes.
No result is claimed here because the current WSL session cannot reach the authorized AD lab.
```
**Command**

```bash
killshot smb DC -u USER -p '[REDACTED]' -d DOMAIN -M sharphound execute
```

**Observed result**

```text
SharpHound Version: 2.10.0.0
Resolved Collection Methods: Group, LocalAdmin, Session, Trusts, ACL, Container, RDP, ObjectProps, DCOM, SPNTargets, PSRemote, CertServices, LdapServices, WebClientService, SmbInfo
CRITICAL|unable to get current domain
```

### Why this result cannot identify a domain

That retained run was performed on the **standalone Windows 11 test VM**, not on a domain-joined GOAD host. SharpHound initializes correctly, resolves its collectors, and then asks Windows for the machine's current Active Directory domain. A workgroup machine has no current domain, so SharpHound reports:

```text
CRITICAL|unable to get current domain
```

Killshot's top-level `-d DOMAIN` value scopes transport authentication; it does **not** silently rewrite SharpHound's own arguments or make a standalone machine domain-joined. For a real collection, execute on a domain-joined host with usable domain context and DC/DNS reachability. If discovery is undesirable, pass SharpHound's domain and controller arguments explicitly through the module:

```bash
killshot smb DOMAIN_HOST -u USER -p '[REDACTED]' -d DOMAIN   -M sharphound execute   --set collection=All   --set extra='--domain DOMAIN --domaincontroller DC --memcache'
```

A successful page must show SharpHound completing collection and producing the BloodHound ZIP. Merely reaching the collector initialization stage is execution evidence, not successful AD enumeration.
