# Automated Tests

> **Status — Passed:** Both repository test entry points completed successfully in the current session.
**Command**

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m unittest discover -s tests -q
```

**Observed result**

```text
154 passed, 5 subtests passed in 7.40s
Ran 136 tests in 6.051s
OK
```

The suite covers CLI parsing, provider selection, transfer behavior, timeout propagation, module schemas, sensitive confirmations, stager/runner generation, Ligolo validation behavior, and lab-setup skip policy.
