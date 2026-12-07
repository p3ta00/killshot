#!/usr/bin/env python3
"""Emit deterministic evidence for the generated wiki's structural parity gates."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
summary = (ROOT / "wiki/SUMMARY.md").read_text(encoding="utf-8")
html = (ROOT / "site/index.html").read_text(encoding="utf-8")
css = (ROOT / "site/assets/killshot.css").read_text(encoding="utf-8")
module_links = set(re.findall(r"\((modules/(?:killshot|native)/[^)]+\.md)\)", summary))
module_links -= {"modules/killshot/index.md", "modules/native/index.md"}
protocols = ["SMB", "LDAP", "WINRM", "MSSQL", "SSH", "RDP"]
positions = [summary.index(f"- {name} Protocol") for name in protocols]
evidence = {
    "reference": "current NetExec GitBook visual/structural traits",
    "claim": "close local reproduction, not pixel identity",
    "protocol_first": positions == sorted(positions),
    "protocol_order": protocols,
    "module_pages_linked": len(module_links),
    "three_column_shell": all(f'class="{name}"' in html for name in ("site-sidebar", "page-content", "page-toc")),
    "sticky_layout": "position: sticky" in css,
    "responsive_layout": "@media" in css,
    "local_brand_asset": "assets/killshot-mark.svg" in html,
    "external_script_or_stylesheet": bool(re.search(r'<(?:script|link)[^>]+(?:src|href)="https?://', html)),
    "generated_pages": json.loads((ROOT / "wiki/manifest.json").read_text(encoding="utf-8"))["pages"],
}
output = ROOT / "docs/wiki-parity-evidence.json"
output.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
print(json.dumps(evidence, indent=2))
