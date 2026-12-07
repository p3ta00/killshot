# Execution Providers

Killshot routes execution through explicit providers. Windows `-x` and `-X` use the staged runner by default. Injected providers remain supported by tests, while non-Windows transports retain their native behavior.

**Command**

```bash
.venv/bin/python -m pytest -q tests/test_cli.py
```

**Observed result**

```text
154-suite baseline includes runner-backed CMD, PowerShell, injected-provider, SSH-key, timeout, transfer, and cleanup coverage.
```

Provider failures identify the phase: authentication, upload, launch, result creation, download, timeout, or cleanup.
