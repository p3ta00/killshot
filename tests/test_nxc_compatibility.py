from pathlib import Path

from killshot_nxc_catalog import (
    build_nxc_compatibility_manifest,
    render_nxc_drift_report,
)


def _module(name: str, protocols=("smb",), option_help="FLAG  enable it") -> str:
    return f'''class NXCModule:
    name = {name!r}
    description = "fixture module"
    supported_protocols = {list(protocols)!r}

    def options(self, context, module_options):
        """{option_help}"""
'''


def test_manifest_discovers_installed_modules_and_reports_upstream_drift(tmp_path: Path):
    installed = tmp_path / "installed"
    upstream = tmp_path / "upstream"
    installed.mkdir()
    upstream.mkdir()
    (installed / "alpha.py").write_text(_module("alpha", ("smb", "winrm")), encoding="utf-8")
    (installed / "local.py").write_text(_module("local"), encoding="utf-8")
    (upstream / "alpha.py").write_text(_module("alpha", ("smb", "winrm")), encoding="utf-8")
    (upstream / "new.py").write_text(_module("new", ("ldap",), "MODE  select mode"), encoding="utf-8")

    manifest = build_nxc_compatibility_manifest(
        [installed],
        [upstream],
        installed_version="1.5.1",
        upstream_version="git:abc123",
    )

    assert manifest["installed"]["count"] == 2
    assert manifest["upstream"]["count"] == 2
    assert manifest["installed"]["modules"]["alpha"] == {
        "description": "fixture module",
        "protocols": ["smb", "winrm"],
        "options_help": "FLAG  enable it",
        "path": str(installed / "alpha.py"),
    }
    assert manifest["drift"] == {
        "version_mismatch": True,
        "missing_from_installed": ["new"],
        "installed_only": ["local"],
        "metadata_changed": [],
    }
    report = render_nxc_drift_report(manifest)
    assert "Installed NetExec: 1.5.1 (2 modules)" in report
    assert "Latest upstream: git:abc123 (2 modules)" in report
    assert "Missing latest modules (1): new" in report
    assert "Installed-only modules (1): local" in report


def test_manifest_without_upstream_is_still_a_complete_installed_catalog(tmp_path: Path):
    installed = tmp_path / "installed"
    installed.mkdir()
    (installed / "one.py").write_text(_module("one"), encoding="utf-8")

    manifest = build_nxc_compatibility_manifest([installed], installed_version="1.5.1")

    assert list(manifest["installed"]["modules"]) == ["one"]
    assert manifest["upstream"] is None
    assert manifest["drift"] is None
    assert "not configured" in render_nxc_drift_report(manifest).lower()


def test_upstream_source_tree_root_resolves_nxc_modules(tmp_path: Path):
    installed = tmp_path / "installed"
    source_root = tmp_path / "NetExec"
    installed.mkdir()
    (source_root / "nxc" / "modules").mkdir(parents=True)
    (installed / "one.py").write_text(_module("one"), encoding="utf-8")
    (source_root / "nxc" / "modules" / "two.py").write_text(_module("two"), encoding="utf-8")

    manifest = build_nxc_compatibility_manifest([installed], [source_root])

    assert manifest["upstream"]["count"] == 1
    assert manifest["drift"]["missing_from_installed"] == ["two"]


def test_manifest_flags_metadata_changes_without_executing_source(tmp_path: Path):
    installed = tmp_path / "installed"
    upstream = tmp_path / "upstream"
    installed.mkdir()
    upstream.mkdir()
    marker = tmp_path / "executed"
    payload = _module("same", ("smb",)) + f'\nPath({str(marker)!r}).touch()\n'
    (installed / "same.py").write_text(payload, encoding="utf-8")
    (upstream / "same.py").write_text(_module("same", ("ldap",)), encoding="utf-8")

    manifest = build_nxc_compatibility_manifest([installed], [upstream])

    assert manifest["drift"]["metadata_changed"] == ["same"]
    assert not marker.exists()
