#!/usr/bin/env python3
"""Validate the Killshot-native wiki, links, evidence blocks, and catalog coverage."""
from __future__ import annotations

import json
import re
import shlex
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
WIKI = ROOT / "wiki"
errors: list[str] = []
pages = sorted(WIKI.rglob("*.md"))

required = {
    "index.md",
    "coverage.md",
    "windows/potato-attacks.md",
    "windows/privesc-enumeration.md",
    "active-directory/ad-enumeration.md",
    "tunneling/ligolo.md",
    "tunneling/chisel.md",
    "execution/sliver.md",
    "architecture/runner-and-stagers.md",
    "architecture/generated-artifacts.md",
    "architecture/evidence-and-cleanup.md",
    "windows/situational-awareness.md",
    "protocols/winrm-and-ssh.md",
    "modules/tool-catalog.md",
    "modules/builtins.md",
    "modules/catalog-boundaries.md",
    "validation/status-matrix.md",
}
found = {str(p.relative_to(WIKI)).replace("\\", "/") for p in pages}
for rel in sorted(required - found):
    errors.append(f"missing required Killshot page: {rel}")

manifest_path = WIKI / "manifest.json"
if not manifest_path.is_file():
    errors.append("missing manifest.json")
else:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("kind") != "killshot-native":
        errors.append("wiki is not marked killshot-native")
    if manifest.get("source_transform") is not False:
        errors.append("wiki still reports source transformation")
    if manifest.get("navigation") != "task-first-with-nested-smb":
        errors.append("wiki navigation is not task-first with nested SMB")
    if manifest.get("theme") != "tokyo-night-neon-local" or manifest.get("offline_assets") is not True:
        errors.append("wiki theme is not the local Tokyo Night asset set")

summary_path = WIKI / "SUMMARY.md"
if summary_path.is_file():
    summary_text = summary_path.read_text(encoding="utf-8")
    positions = [summary_text.find(f"- {name} Protocol") for name in ("SMB", "LDAP", "WINRM", "MSSQL", "SSH", "RDP")]
    if any(position < 0 for position in positions) or positions != sorted(positions):
        errors.append("protocol-first navigation headings are missing or out of order")
    module_links = set(re.findall(r"\((modules/(?:killshot|native)/[^)]+\.md)\)", summary_text))
    module_links -= {"modules/killshot/index.md", "modules/native/index.md"}
    if len(module_links) != 185:
        errors.append(f"navigation module-link coverage mismatch: {len(module_links)} != 185")
else:
    errors.append("missing SUMMARY.md")
for asset in ("assets/killshot.css", "assets/killshot.js", "assets/killshot-mark.svg"):
    if not (WIKI / asset).is_file():
        errors.append(f"missing local theme asset: {asset}")

link_re = re.compile(r"(?<!!)\[[^]]+]\(([^)]+)\)")
for page in pages:
    rel = page.relative_to(WIKI)
    text = page.read_text(encoding="utf-8")
    if text.count("```") % 2:
        errors.append(f"unbalanced fenced block: {rel}")
    if "bash killshot.sh" in text:
        errors.append(f"legacy repository-wrapper invocation remains: {rel}")
    if "[+] Full output:" in text:
        errors.append(f"implicit output-file behavior remains: {rel}")
    if re.search(r"(?m)^ligolo-proxy\\b", text):
        errors.append(f"manual Ligolo proxy command remains in Killshot workflow: {rel}")
    if text.count("**Command**") != text.count("**Observed result**"):
        errors.append(f"command/result block mismatch: {rel}")
    if re.search(r"!\[[^]]*]\(|<img\b|<figure\b", text, re.I):
        errors.append(f"screenshot/image remains: {rel}")
    if "{% content-ref" in text or "{% endcontent-ref" in text:
        errors.append(f"GitBook content-ref remains: {rel}")
    if any(0xE000 <= ord(char) <= 0xF8FF for char in text):
        errors.append(f"private-use icon/glyph remains: {rel}")
    for target in link_re.findall(text):
        if target.startswith(("http://", "https://", "mailto:", "#", "/pages/", "<")):
            continue
        clean = target.split("#", 1)[0].split("?", 1)[0]
        if not clean or not clean.endswith(".md"):
            continue
        destination = (page.parent / clean).resolve()
        try:
            destination.relative_to(WIKI.resolve())
        except ValueError:
            errors.append(f"link escapes wiki: {rel} -> {target}")
            continue
        if not destination.is_file():
            errors.append(f"broken link: {rel} -> {target}")

# Verify that every current Killshot and classified compatibility module has an individual page.
try:
    from killshot_module_catalog import MODULES
    catalog = "\n".join(
        (WIKI / name).read_text(encoding="utf-8")
        for name in ("modules/tool-catalog.md", "modules/builtins.md", "windows/potato-attacks.md")
    )
    for name in MODULES:
        if f"`{name}`" not in catalog:
            errors.append(f"module missing from wiki catalog: {name}")
        expected = WIKI / "modules" / "killshot" / f"{name.lower()}.md"
        if not expected.is_file():
            errors.append(f"individual Killshot module page missing: {name}")
        else:
            text = expected.read_text(encoding="utf-8")
            for heading in ("Synopsis", "Usage", "Supported Protocols", "Actions", "Module Options", "Examples"):
                if f"## {heading}" not in text:
                    errors.append(f"Killshot module page missing {heading}: {name}")
    routing = json.loads((ROOT / "fixtures" / "nxc-runner-routing.json").read_text(encoding="utf-8"))
    def slug(name: str) -> str:
        return "".join(ch.lower() if ch.isalnum() or ch in "-_" else "-" for ch in name).strip("-")
    native_slugs = {}
    used_native_slugs = set()
    for name in sorted(routing):
        candidate = slug(name)
        if candidate in used_native_slugs:
            suffix = 2
            while f"{candidate}-{suffix}" in used_native_slugs:
                suffix += 1
            candidate = f"{candidate}-{suffix}"
        native_slugs[name] = candidate
        used_native_slugs.add(candidate)
    for name in routing:
        native_page = WIKI / "modules" / "native" / f"{native_slugs[name]}.md"
        if not native_page.is_file():
            errors.append(f"individual compatibility module page missing: {name}")
        else:
            text = native_page.read_text(encoding="utf-8")
            for heading in ("Synopsis", "Usage", "Supported Protocols", "Actions", "Module Options", "Examples"):
                if f"## {heading}" not in text:
                    errors.append(f"compatibility module page missing {heading}: {name}")
    killshot_count = len(list((WIKI / "modules" / "killshot").glob("*.md"))) - 1
    native_count = len(list((WIKI / "modules" / "native").glob("*.md"))) - 1
    if killshot_count != len(MODULES):
        errors.append(f"Killshot module page count mismatch: {killshot_count} != {len(MODULES)}")
    if native_count != len(routing):
        errors.append(f"compatibility module page count mismatch: {native_count} != {len(routing)}")
except Exception as exc:
    errors.append(f"could not validate module pages: {exc}")

# Exact built-in syntax is the source of truth for every copyable workflow.
try:
    from killshot_cli import parse_args
    audit = json.loads((ROOT / "fixtures" / "killshot_builtin_exact_syntax_audit.json").read_text(encoding="utf-8"))
    task_text = "\n".join(path.read_text(encoding="utf-8") for path in (WIKI / "tasks").glob("*.md"))
    bash_re = re.compile(r"```bash\n([^`]+?)\n```", re.S)
    placeholder_re = re.compile(r"TARGET|\bUSER\b|<[^>]+>|\[[^\]]+\]|NAME=VALUE|\|(?:-p|-H|-k)|\b(?:PASS|PASSWORD|DOMAIN|COMMAND|VALUE)\b")
    for entry in audit["modules"]:
        detail = WIKI / "modules" / "killshot" / f"{entry['module']}.md"
        text = detail.read_text(encoding="utf-8")
        usage = text.split("## Usage", 1)[1].split("## Supported Protocols", 1)[0]
        if "```" in usage or "Examples" not in usage or "literal" not in usage.lower():
            errors.append(f"built-in Usage is not a concise Examples link: {entry['module']}")
        for command in [*entry["exact_commands"].values(), *entry["conditional_variant_commands"]]:
            if command not in bash_re.findall(text):
                errors.append(f"audited command missing from module page: {entry['module']}: {command}")
            smb_pages=set(manifest.get("smb_builtin_pages", []))
            if f"modules/killshot/{entry['module']}.md" not in smb_pages and command not in bash_re.findall(task_text):
                errors.append(f"audited command missing from task pages: {entry['module']}: {command}")
            try:
                parsed = parse_args(shlex.split(command)[1:])
                if parsed.module != entry["module"]:
                    errors.append(f"audited command parsed to wrong module: {entry['module']}: {command}")
            except (SystemExit, Exception) as exc:
                errors.append(f"audited command is not parser-valid: {entry['module']}: {exc}")
    for page in [*(WIKI / "modules" / "killshot").glob("*.md"), *(WIKI / "tasks").glob("*.md")]:
        for command in bash_re.findall(page.read_text(encoding="utf-8")):
            match = placeholder_re.search(command)
            if match:
                errors.append(f"placeholder in copyable built-in command: {page.relative_to(WIKI)}: {match.group()}")
    css = (WIKI / "assets" / "killshot.css").read_text(encoding="utf-8").lower()
    for token in ("color-scheme: light", "#fff", "#ffffff", "#f7f7f8", "#e7e7e9", "#242428", "#18181b", "#17171a", "rgba(255,255,255"):
        if token in css:
            errors.append(f"legacy light theme color remains: {token}")
except Exception as exc:
    errors.append(f"could not validate exact built-in documentation syntax: {exc}")

if errors:
    print("\n".join(errors))
    raise SystemExit(f"wiki validation failed with {len(errors)} error(s)")
print(f"wiki validation passed: {len(pages)} native pages, catalog, links, fences, redaction, and result blocks checked")
