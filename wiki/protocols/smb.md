# SMB Operations

Killshot's SMB modules use authenticated protocol operations rather than pretending file transfer is a generic shell command.

- `smb-shares`: enumerate shares.
- `smb-spider`: recursively enumerate a selected share with bounded depth.
- `smb-dir`: list a selected directory.
- `smb-get`: download one authorized file and verify the local artifact.
- Stock SMB modules retain their native NetExec connection API.

**Command**

```bash
killshot smb TARGET -u USER -p '[REDACTED]' -M smb-shares execute
```

**Observed result**

```text
[environment-dependent]
Share name, access level, and remark are returned by the live SMB service.
No fabricated share list is shown.
```
