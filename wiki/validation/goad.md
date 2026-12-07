# GOAD Validation

The authorized GOAD run preserved native protocol behavior and did not change Kali routes.

| Validation | Result |
|---|---:|
| Killshot CMD runner | 5/5 hosts passed |
| Killshot PowerShell runner | 5/5 hosts passed |
| Corrected bounded module rerun | 7/7 passed |
| Tier-1 existing-role modules | 18 passed, 2 meaningful-result failures, 0 timeout |
| MSSQL linked-server execution | Passed; returned `essos\sql_svc` |
| Defender inventory | Enabled and real-time protection enabled on all five hosts |

**Command**

```bash
cat results/goad/runner-summary.json
```

**Observed result**

```text
{"counts":{"pass":10,"fail":0,"timeout":0},"results":[...five CMD and five PowerShell validations...]}
```

The two tier-1 failures returned process exit code zero but no meaningful module result. They remain failures, demonstrating that Killshot's validation is result-aware.
