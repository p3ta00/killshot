# WinRM and SSH

Killshot supports `ssh`, `winrm`, `smb`, and `mssql` protocol surfaces. WinRM and SSH have direct adapters in addition to the `NetExecProvider` abstraction.

| Path | Implementation note | Status |
|---|---|---|
| WinRM | `pypsrp` copy/fetch/execute plus staged tool and Sliver paths | Built; runner/provider behavior unit-tested |
| SSH | Native `ssh`/`sshpass`, optional `--key-file`, staged native execution | Built; key propagation tests passed |
| NetExec provider | Concrete `ExecutionProvider` using `-x`, `-X`, upload staging, and optional `--no-output` | Built and runner-backed SMB path live-validated |

**Command**

```bash
killshot ssh TARGET -u USER --key-file ~/.ssh/id_ed25519 -M inventory execute
killshot winrm TARGET -u USER -p '[REDACTED]' -X 'Write-Output KILLSHOT_PS_OK'
```

**Observed result**

```text
SSH key propagation, WinRM provider selection, PowerShell mode, timeout handling, and result normalization are covered by the passing automated suite.
Fresh live output is not claimed while the authorized targets are unreachable from this WSL session.
```
