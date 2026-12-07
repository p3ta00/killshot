# RDP Operations

`rdp-shell` and `rdp-exec` launch an authorized FreeRDP alternate shell and can map an operator-selected drive. They require a real RDP service and suitable credentials.

**Command**

```bash
killshot smb TARGET -u USER -p '[REDACTED]' --local-auth -M rdp-exec execute --set command='cmd.exe /c whoami' --set drive=/home/operator/share
```

**Observed result**

```text
Not live-validated in the current retained evidence set.
Required evidence: successful RDP authentication plus the alternate-shell process result.
```

Killshot does not describe an RDP process launch as successful without an observed session or output artifact.
