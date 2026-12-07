# Evidence and Cleanup

> **Status — Live-validated:** GOAD runner output was captured, printed, and temporary artifacts were removed.
**Command**

```bash
killshot smb TARGET -u USER -p '[REDACTED]' -x 'whoami & dir C:\Windows\Temp'
```

**Observed result**

```text
DOMAIN\administrator
 Directory of C:\Windows\Temp
[+] command executed through Killshot runner
```
**Command**

```bash
killshot smb TARGET -u USER -p '[REDACTED]' -x whoami -o test.txt
```

**Observed result**

```text
[+] Output written: test.txt
```

Results are printed in full by default. A persistent local file is created only when `-o FILE` or `--output FILE` is supplied. Killshot may use a temporary target-side result file internally to make runner output reliable, but it downloads, reads, and removes that transport artifact without presenting it as the operator's output destination.
