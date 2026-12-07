# LDAP Operations

Killshot provides native `ldap-users` and `ldap-module` operations and does not reroute LDAP modules through the Windows runner. This preserves bind state, directory context, and module-specific callbacks.

**Command**

```bash
killshot smb 192.168.56.10 -u administrator -p '[REDACTED]' -d sevenkingdoms.local -M ldap-module execute --set name=pre2k
```

**Observed result**

```text
PRE2K  192.168.56.10  389  KINGSLANDING  Pre-created computer account: KSLABPC$
PRE2K  192.168.56.10  389  KINGSLANDING  [+] Found 1 pre-created computer account
PRE2K  192.168.56.10  389  KINGSLANDING  [-] TGT path blocked by lab DNS resolution
```

Discovery succeeded; the subsequent TGT step failed. The page does not collapse that partial result into a full pass.
