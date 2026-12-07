# Killshot wiki maintenance

The wiki is generated from Killshot's own module catalog and curated, redacted validation evidence. It does **not** download or transform NetExec documentation.

## Rebuild

```bash
cd /home/p3ta/dev/01-projects/killshot
.venv/bin/python scripts/build_killshot_wiki.py
.venv/bin/python scripts/validate_killshot_wiki.py
.venv/bin/python -m mkdocs build --strict
```

## Serve locally

```bash
.venv/bin/python -m mkdocs serve --dev-addr 0.0.0.0:8769
```

Open `http://localhost:8769/` on the Windows host.

## Status rules

Every feature must be labeled as one of:

- **Built** — implementation and automated tests exist.
- **Live-validated** — a meaningful result was observed on an authorized target.
- **Environment-blocked** — the required privilege, service, product, role, OS, hardware, or network path was absent.
- **Not live-validated** — no execution claim is made.

A zero exit code is never sufficient when a module requires output, a finding, a downloaded result, a file, a connection, or another explicit completion artifact.

## Evidence and redaction

- Use `[REDACTED]` for passwords, hashes, tokens, cookies, keys, and fixture secrets.
- Preserve the host role and meaningful output while removing secret values.
- Do not claim fixture discovery proves full product exploitation or decryption.
- Do not fabricate terminal output for blocked or untested features.
- Pair rendered command blocks with an observed-result block or an explicit environment-dependent/not-validated result.

## Rendering

`mkdocs.yml` uses the Read the Docs theme. `wiki/assets/killshot.css` replaces icon-font glyphs with plain text or Unicode because the theme's bundled Font Awesome paths can fail in local browsers.
