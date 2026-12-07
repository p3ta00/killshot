import json
import subprocess
import sys
from pathlib import Path

from killshot_cli import KillshotCLI, parse_args
from killshot_module_catalog import MODULES, module_help, module_list
from killshot_nxc_catalog import default_nxc_module_paths, discover_nxc_modules

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_HELP_HEADINGS = (
    "Synopsis", "Usage", "Supported Protocols", "Actions", "Module Options", "Examples",
)


def test_all_builtins_have_nxc_style_complete_help():
    for name in MODULES:
        text = module_help(name)
        for heading in REQUIRED_HELP_HEADINGS:
            assert f"{heading}:" in text, (name, heading)
        assert f"-M {name}" in text
        assert "killshot " in text


def test_all_discovered_passthrough_modules_have_complete_help_and_listing():
    discovered = discover_nxc_modules(default_nxc_module_paths())
    assert discovered, "the installed NetExec module catalog is required for this test"
    listing = module_list(discovered)
    for name, info in discovered.items():
        text = module_help(name, discovered)
        for heading in REQUIRED_HELP_HEADINGS:
            assert f"{heading}:" in text, (name, heading)
        assert f"-M {name}" in text
        assert all(protocol in text for protocol in info.supported_protocols)
        assert name in listing


def test_passthrough_help_is_offline_and_does_not_authenticate(monkeypatch):
    discovered = discover_nxc_modules(default_nxc_module_paths())
    name = next(iter(discovered))
    args = parse_args(["smb", "TARGET", "-u", "USER", "-M", name, "help"])
    output = []
    monkeypatch.setattr("killshot_cli.discover_nxc_modules", lambda _paths: discovered)
    cli = KillshotCLI(args, output=output.append)
    monkeypatch.setattr(cli, "authenticate", lambda: (_ for _ in ()).throw(AssertionError("auth called")))
    assert cli.run() == 0
    assert "Usage:" in "\n".join(output)


def test_builtin_options_is_offline_nxc_style(monkeypatch):
    args = parse_args(["smb", "-M", "seatbelt", "--options"])
    output = []
    cli = KillshotCLI(args, output=output.append)
    monkeypatch.setattr(cli, "authenticate", lambda: (_ for _ in ()).throw(AssertionError("auth called")))
    assert cli.run() == 0
    rendered = "\n".join(output)
    assert "Module Options:" in rendered
    assert "Usage:" in rendered


def test_generated_wiki_has_complete_nxc_shaped_page_for_every_module():
    subprocess.run([sys.executable, "scripts/build_killshot_wiki.py"], cwd=ROOT, check=True)
    subprocess.run([sys.executable, "scripts/validate_killshot_wiki.py"], cwd=ROOT, check=True)
    discovered = discover_nxc_modules(default_nxc_module_paths())
    manifest = json.loads((ROOT / "wiki/manifest.json").read_text())
    assert manifest["modules"] == len(MODULES)
    assert manifest["compatibility_modules"] == len(discovered)
    assert manifest["individual_module_pages"] == len(MODULES) + len(discovered)
    pages = [p for p in (ROOT / "wiki/modules/killshot").glob("*.md") if p.name != "index.md"]
    pages += [p for p in (ROOT / "wiki/modules/native").glob("*.md") if p.name != "index.md"]
    assert len(pages) == len(MODULES) + len(discovered)
    for page in pages:
        text = page.read_text()
        for heading in ("## Synopsis", "## Usage", "## Supported Protocols", "## Actions", "## Module Options", "## Examples"):
            assert heading in text, (page, heading)
        if "## Not runnable through Killshot" in text:
            assert "```bash" not in text, page
        else:
            assert "```bash" in text and "killshot " in text, page
