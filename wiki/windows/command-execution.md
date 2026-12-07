# Windows Command Execution

> **Status — Live-validated:** Five GOAD hosts passed both CMD and PowerShell: 10/10, no failures or timeouts.
**Command**

```bash
killshot smb 192.168.56.10 -u administrator -p '[REDACTED]' -d sevenkingdoms.local -x 'whoami & dir C:\Windows\Temp'
```

**Observed result**

```text
sevenkingdoms\administrator
 Volume in drive C is Windows 2019
 Directory of C:\Windows\Temp
[+] command executed through Killshot runner
```

The displayed command output is authoritative. Internally, Killshot still requires the runner to create and return a result before it reports success; an underlying launcher exit code of zero is insufficient. That temporary capture file is removed. Use `-o FILE` only when persistent local output is wanted.
