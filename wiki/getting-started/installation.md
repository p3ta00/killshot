# Installation

> **Status — Built:** The repository and Python environment are installed in WSL Kali.
**Command**

```bash
cd /home/p3ta/dev/01-projects/killshot
python -m venv --system-site-packages .venv
.venv/bin/pip install -r requirements-ops.txt
killshot check
```

**Observed result**

```text
[+] Killshot CLI loaded
[+] Module catalog available
[+] Runner, stager, and tool paths checked
```

The exact dependency and binary checks are performed by `killshot check`; a missing executable is a preflight failure, not a successful module run.
