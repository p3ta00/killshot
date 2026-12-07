# RDP operator tasks

Commands are grouped by workflow. Every command is literal and parser-validated.

## [Launch an authorized RDP alternate shell through Killshot/FreeRDP — rdp-shell](../modules/killshot/rdp-shell.md)

Launch an authorized RDP alternate shell through Killshot/FreeRDP.

### Execute workflow

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M rdp-shell execute
```

## [Launch a specified authorized command as an RDP alternate shell — rdp-exec](../modules/killshot/rdp-exec.md)

Launch a specified authorized command as an RDP alternate shell.

### Execute workflow

```bash
killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' --local-auth -M rdp-exec execute --set command='whoami /all'
```
