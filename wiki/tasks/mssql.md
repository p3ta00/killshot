# MSSQL operator tasks

Commands are grouped by workflow. Every command is literal and parser-validated.

## [Run an authorized SQL query through Killshot's authenticated MSSQL transport — mssql-query](../modules/killshot/mssql-query.md)

Run an authorized SQL query through Killshot's authenticated MSSQL transport.

### Execute workflow

```bash
killshot mssql 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M mssql-query execute
```
