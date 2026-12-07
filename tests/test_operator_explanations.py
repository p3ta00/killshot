import re
import subprocess
import sys
from pathlib import Path
from killshot_module_catalog import MODULES
ROOT = Path(__file__).resolve().parents[1]
SECTIONS = ("What it does", "Why and when to use it", "How Killshot runs it", "Prerequisites and permissions", "Successful output and artifacts", "Important options and modes", "Safety and cleanup")
def build(): subprocess.run([sys.executable, "scripts/build_killshot_wiki.py"], cwd=ROOT, check=True)
def section(text, heading):
    match = re.search(rf"## {re.escape(heading)}\n\n(.+?)(?=\n## |\Z)", text, re.S)
    assert match, heading
    return match.group(1).strip()
def test_every_builtin_page_teaches_operator_specific_behavior():
    build(); seen = {heading: set() for heading in SECTIONS}
    for name in MODULES:
        text = (ROOT / "wiki/modules/killshot" / f"{name}.md").read_text()
        for heading in SECTIONS:
            body = section(text, heading)
            assert len(re.sub(r"[`*#|]", "", body)) >= 90, (name, heading, body)
            assert body not in seen[heading], (name, heading, "duplicated section")
            seen[heading].add(body)
def test_canary_documents_end_to_end_contract_and_exact_modes():
    build(); text = (ROOT / "wiki/modules/killshot/canary.md").read_text().lower()
    for fact in ("benign", "end-to-end", "unique token", "local output", "stages", "runs", "verifies", "cleans", "outbound tcp", "routing", "before sliver", "does not prove", "--set callback=", "--set port="): assert fact in text, fact
    assert "killshot generate -m canary" in text
    assert "killshot smb 192.0.2.10 -u labuser -p 'examplepassword1!' -m canary execute" in text
    assert "killshot smb 192.0.2.10 -u labuser -p 'examplepassword1!' -m canary execute --set callback=192.0.2.20 --set port=4444" in text
def test_rubeus_explains_default_triage_and_sensitive_boundary():
    build(); text = (ROOT / "wiki/modules/killshot/rubeus.md").read_text().lower()
    assert "kerberos abuse toolkit" not in section(text, "what it does").lower()
    for fact in ("ticket", "triage", "default", "--confirm-sensitive rubeus", "logon session"): assert fact in text, fact
def test_compatibility_pages_explain_route_or_unavailability():
    build()
    for page in (ROOT / "wiki/modules/native").glob("*.md"):
        if page.name == "index.md": continue
        text = page.read_text()
        for heading in ("What it does", "Why and when to use it", "Prerequisites and permissions", "Successful output and artifacts"): assert len(section(text, heading)) >= 70, (page.name, heading)
        if "## Not runnable through Killshot" in text:
            unavailable = section(text, "Not runnable through Killshot")
            assert "unavailable" in unavailable.lower() or "parser" in unavailable.lower()
            assert "```bash" not in unavailable
def test_task_page_labels_are_operator_oriented():
    build()
    for page in (ROOT / "wiki/tasks").glob("*.md"):
        for label in re.findall(r"^## \[(.+?)\]", page.read_text(), re.M): assert len(label.split()) >= 2, (page.name, label)
