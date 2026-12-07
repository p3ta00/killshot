import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build_wiki():
    subprocess.run([sys.executable, "scripts/build_killshot_wiki.py"], cwd=ROOT, check=True)


def test_theme_is_local_gitbook_shaped_and_branded():
    build_wiki()
    config = (ROOT / "mkdocs.yml").read_text()
    template = (ROOT / "theme/main.html").read_text()
    css = (ROOT / "wiki/assets/killshot.css").read_text()
    assert "custom_dir: theme" in config
    assert "highlightjs: false" in config
    for marker in ("site-header", "site-sidebar", "page-shell", "page-toc", "mobile-nav-toggle"):
        assert marker in template
    assert "Killshot" in template
    assert "assets/killshot-mark.svg" in template
    assert not re.search(r'(?:src|href)=["\']https?://', template)
    for token in ("--sidebar-width", "--toc-width", "position: sticky", "grid-template-columns", "@media"):
        assert token in css
    assert "wy-nav-side" not in css


def test_navigation_is_protocol_first_and_links_every_module_page():
    build_wiki()
    summary = (ROOT / "wiki/SUMMARY.md").read_text()
    protocol_positions = [summary.index(f"- {name} Protocol") for name in ("SMB", "LDAP", "WINRM", "MSSQL", "SSH", "RDP")]
    assert protocol_positions == sorted(protocol_positions)
    assert protocol_positions[0] < summary.index("- Architecture")
    links = set(re.findall(r"\((modules/(?:killshot|native)/[^)]+\.md)\)", summary))
    pages = {
        str(p.relative_to(ROOT / "wiki")).replace("\\", "/")
        for directory in (ROOT / "wiki/modules/killshot", ROOT / "wiki/modules/native")
        for p in directory.glob("*.md") if p.name != "index.md"
    }
    assert len(pages) == 185
    assert pages <= links
    assert len(links - {"modules/killshot/index.md", "modules/native/index.md"}) == 185
    manifest = json.loads((ROOT / "wiki/manifest.json").read_text())
    assert manifest["individual_module_pages"] == 185
    assert manifest["navigation"] == "task-first-with-nested-smb"
    assert manifest["theme"] == "tokyo-night-neon-local"


def test_built_html_exposes_accessible_three_column_document_shell():
    build_wiki()
    subprocess.run([sys.executable, "-m", "mkdocs", "build", "--strict"], cwd=ROOT, check=True)
    html = (ROOT / "site/index.html").read_text()
    for marker in ('class="site-header"', 'class="site-sidebar"', 'class="page-content"', 'class="page-toc"'):
        assert marker in html
    assert 'aria-label="Primary navigation"' in html
    assert 'aria-label="On this page"' in html
    assert "https://cdnjs.cloudflare.com" not in html
    assert "readthedocs" not in html.lower()
