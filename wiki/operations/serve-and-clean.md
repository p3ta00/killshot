# Serve, Results, and Cleanup

**Command**

```bash
killshot serve 8000
killshot clean
```

**Observed result**

```text
serve: exposes the current Killshot workspace on the selected local HTTP port
clean: removes generated local workspace artifacts after confirmation/policy checks
```

For this wiki, use the MkDocs server at `http://localhost:8769/`. Killshot's payload file server and the documentation server are separate services.
