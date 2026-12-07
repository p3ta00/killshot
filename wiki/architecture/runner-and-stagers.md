# Runner and Stagers

> **Status — Live-validated:** Runner-backed CMD and PowerShell passed on all five GOAD hosts.
**Command**

```bash
killshot smb 192.168.56.10 -u administrator -p '[REDACTED]' -d sevenkingdoms.local -X 'Write-Output KILLSHOT_PS_OK'
```

**Observed result**

```text
[+] Uploaded command-runner.exe -> \Windows\Temp\killshot-command-runner-[ID].exe
KILLSHOT_PS_OK
[+] command executed through Killshot runner
```

## Generation modes

- `killshot generate --runner` builds the runner.
- `killshot tool NAME` converts a configured tool into a generated artifact.
- `killshot stager NAME` creates a PowerShell stager.
- `--inline` selects the in-memory stager path.
- Native tools such as Ligolo and Chisel use detached execution and require a live connection check rather than stdout alone.

A launch without output, an evidence file, a downloaded result, or a verified connection is **not** success.
