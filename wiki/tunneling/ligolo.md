# Ligolo Integration

> **Status — Built:** The module generates and launches the native Ligolo agent as a detached process. Unit tests verify automatic proxy lifecycle and established-connection classification. A fresh live tunnel is blocked while the target network is unreachable.
**Command**

```bash
killshot validate --modules ligolo-agent --protocol winrm --target TARGET --username USER --password '[REDACTED]' --lhost LHOST
```

**Observed result**

```text
ligolo-agent: 0
validated=1 skipped=0 failed=0
```

`killshot validate` starts and owns a temporary Ligolo proxy when `--ligolo-connect` is omitted, launches the agent, checks for an established TCP connection, and stops only the proxy it created. Detached process creation alone is not success. Killshot does **not** alter host or Kali routes automatically.
