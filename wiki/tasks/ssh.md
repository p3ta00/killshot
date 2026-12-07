# SSH operator tasks

Commands are grouped by workflow. Every command is literal and parser-validated.

## [Configure an intentionally vulnerable Windows credential/WinRM lab fixture (WinRM exposed to the lab network) — lab-setup](../modules/killshot/lab-setup.md)

Configure an intentionally vulnerable Windows credential/WinRM lab fixture (WinRM exposed to the lab network).

### Execute workflow

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M lab-setup execute --confirm-sensitive lab-setup
```
