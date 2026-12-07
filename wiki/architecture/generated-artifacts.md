# Generated Artifacts

Killshot contains more generation paths than the NetExec-style operational module catalog exposes.

## Runner implementations

| Runner | Implementation | Honest status |
|---|---|---|
| C runner | `runner_c_builder.py` and `runner_src/runner_template.c`; emits XOR-encoded `runner_c.dat` | Built and covered by generator tests |
| Go runner | `gen_runner.py`; supports local thread, remote-process, and EnumWindows callback strategies | Built; strategy-specific live evidence varies |
| Nim runner | `gen_nim_runner.py` and `runner.nim` | Built and decoder-tested |
| Command runner | `tools/windows/command-runner.exe`; CMD/PowerShell result-file capture | Live-validated 10/10 on GOAD |
| Service-aware runner | `gen_service_exe.py` and `runner_src/service_runner.go`; restores the original service path | Built; generation tested, live mutation not claimed |

## Stager and delivery modes

- PowerShell inline: in-memory C# loader.
- PowerShell standard: downloads and decodes a temporary runner.
- Local and remote runner loading with SHA-256 verification.
- SSH, WinRM, and SMB delivery adapters.
- Sliver or MSF generation; Sliver beacon/session and mTLS/HTTP/HTTPS modes.
- MSI, MSBuild, InstallUtil, HTA, LNK/ISO, XSL, and service-EXE generators.

**Command**

```bash
killshot generate --runner
killshot stager sharpup -l LHOST --inline
```

**Observed result**

```text
[+] Generated runner artifact
[+] Generated polymorphic stager
Automated generator tests passed; this output describes artifact generation, not target execution.
```
