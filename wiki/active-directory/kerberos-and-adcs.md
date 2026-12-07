# Kerberos and AD CS

Killshot exposes staged `rubeus`, `certify`, and `krbrelayup` modules plus client-side `kerberos-s4u`, `adcs-request`, `adcs-auth`, and `adcs-template` operations.

**Command**

```bash
killshot smb 192.168.56.10 -u administrator -p '[REDACTED]' -d sevenkingdoms.local -M ldap-module execute --set name=adcs
```

**Observed result**

```text
[+] AD CS enrollment services discovered
[+] Web enrollment present on authorized GOAD CA hosts
[+] ESC8-compatible enrollment path reported
```

AD CS request/auth/template operations are mutating or identity-sensitive. Template changes require backup and restore. The GOAD evidence validates real CA/web-enrollment presence; it does not mean every certificate-abuse primitive was executed.
