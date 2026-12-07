# Authentication and Targets

Killshot accepts NetExec-compatible SMB/WinRM authentication, SSH credentials or keys, and protocol-specific identities. It retains NetExec's target expansion and authentication behavior where that native behavior is required.

**Command**

```bash
killshot smb 192.168.56.10 -u administrator -p '[REDACTED]' -d sevenkingdoms.local -x whoami
```

**Observed result**

```text
[+] Authentication succeeded: administrator@192.168.56.10 via smb; platform=windows
[*] Windows Server 2019 Build 17763 x64 (name:KINGSLANDING) (domain:sevenkingdoms.local)
sevenkingdoms\administrator
[+] command executed through Killshot runner
```

Passwords, hashes, cookies, private keys, and generated secrets must never be committed to evidence or this wiki.
