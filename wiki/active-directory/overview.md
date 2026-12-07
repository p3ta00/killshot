# Active Directory Operations

Killshot provides three AD layers:

1. **Native protocol modules:** `ldap-users`, `ldap-module`, SMB/LDAP stock modules, and NetExec connection objects.
2. **Client-side tooling:** BloodHound.py, BloodyAD, Certipy, and Impacket S4U workflows.
3. **Staged Windows tools:** ADSearch, SharpHound, Rubeus, Certify, Whisker, KrbRelayUp, SharpGPOAbuse, Snaffler, and SQLRecon.

Mutating modules such as RBCD, shadow credentials, AD CS template writes, and GPO abuse must have explicit scope, a backup, and a reset path.
