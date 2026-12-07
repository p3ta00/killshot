import json
from pathlib import Path

from killshot_nxc_validation import (
    FixtureCapabilities,
    build_validation_plan,
    main,
    render_validation_report,
)


def _module(name, protocols=("smb",), description="fixture", body="", options="FLAG  enable"):
    return f'''class NXCModule:
    name = {name!r}
    description = {description!r}
    supported_protocols = {list(protocols)!r}
    def options(self, context, module_options):
        """{options}"""
    def on_login(self, context, connection):
        {body or "pass"}
'''


def _fixture(**overrides):
    values = dict(
        target_kind="standalone_windows",
        domain_joined=False,
        protocols=frozenset({"smb", "winrm"}),
        services=frozenset({"smb", "winrm"}),
        privilege="admin",
        external_products=frozenset(),
        safe_categories=frozenset({"inventory", "configuration-read"}),
    )
    values.update(overrides)
    return FixtureCapabilities(**values)


def test_plan_emits_one_complete_record_per_discovered_module(tmp_path: Path):
    (tmp_path / "enum.py").write_text(_module("enum-shares", body='connection.shares()'), encoding="utf-8")
    (tmp_path / "ldap.py").write_text(_module("ldap-check", ("ldap",), body='connection.search("(cn=*)")'), encoding="utf-8")

    report = build_validation_plan([tmp_path], _fixture())

    assert report["module_count"] == 2
    assert [record["module"] for record in report["records"]] == ["enum-shares", "ldap-check"]
    assert set(report["records"][0]) == {
        "module", "protocols", "route", "static", "classification", "live_eligible",
        "reasons", "dry_run_commands", "category",
    }
    assert report["records"][0]["static"] == {"syntax": "pass", "options": "pass"}
    assert report["records"][1]["classification"] == "skip"
    assert "no supported protocol available" in report["records"][1]["reasons"]


def test_dangerous_capabilities_are_default_denied_even_when_protocol_matches(tmp_path: Path):
    cases = {
        "dump-lsass": "credential-dumping",
        "remove-mic": "destructive",
        "petitpotam": "coercion",
        "runasppl": "persistence",
        "zerologon": "exploitation",
        "disable-tamper": "security-control-change",
    }
    for name in cases:
        (tmp_path / f"{name}.py").write_text(_module(name), encoding="utf-8")

    records = {r["module"]: r for r in build_validation_plan([tmp_path], _fixture())["records"]}

    for name, category in cases.items():
        assert records[name]["category"] == category
        assert records[name]["classification"] == "blocked"
        assert records[name]["live_eligible"] is False
        assert any("default-deny safety policy" in reason for reason in records[name]["reasons"])
        assert records[name]["dry_run_commands"] == []


def test_known_exploit_and_credential_modules_never_become_live_from_benign_words(tmp_path: Path):
    cases = (
        "printnightmare", "smbghost", "gpp_password", "security-questions",
        "ntlm_reflection", "install_elevated", "slinky", "uac",
    )
    for name in cases:
        (tmp_path / f"{name}.py").write_text(
            _module(name, description="configuration inventory check"), encoding="utf-8"
        )

    records = {r["module"]: r for r in build_validation_plan([tmp_path], _fixture())["records"]}

    for name in cases:
        assert records[name]["classification"] == "blocked"
        assert records[name]["live_eligible"] is False


def test_live_requires_allowlisted_benign_category_and_fixture_capabilities(tmp_path: Path):
    (tmp_path / "shares.py").write_text(_module("enum-shares", body="connection.shares()"), encoding="utf-8")
    (tmp_path / "domain.py").write_text(_module("domain-users", ("ldap",)), encoding="utf-8")
    (tmp_path / "mssql.py").write_text(_module("mssql-inventory", ("mssql",)), encoding="utf-8")

    records = {r["module"]: r for r in build_validation_plan([tmp_path], _fixture())["records"]}

    assert records["enum-shares"]["classification"] == "live"
    assert records["enum-shares"]["dry_run_commands"] == ["nxc smb <TARGET> -M enum-shares"]
    assert records["domain-users"]["classification"] == "skip"
    assert "requires a domain-joined fixture" in records["domain-users"]["reasons"]
    assert records["mssql-inventory"]["classification"] == "skip"
    assert "no supported protocol available" in records["mssql-inventory"]["reasons"]


def test_external_product_and_privilege_requirements_are_explicit(tmp_path: Path):
    (tmp_path / "veeam.py").write_text(_module("veeam-inventory"), encoding="utf-8")
    (tmp_path / "admin.py").write_text(_module("enum-av", description="requires admin inventory"), encoding="utf-8")

    records = {r["module"]: r for r in build_validation_plan(
        [tmp_path], _fixture(privilege="low")
    )["records"]}

    assert "requires external product: veeam" in records["veeam-inventory"]["reasons"]
    assert "requires admin privilege" in records["enum-av"]["reasons"]


def test_cli_writes_json_and_text_report_without_execution(tmp_path: Path, capsys):
    modules = tmp_path / "modules"
    modules.mkdir()
    (modules / "shares.py").write_text(_module("enum-shares", body="connection.shares()"), encoding="utf-8")
    fixture = tmp_path / "fixture.json"
    fixture.write_text(json.dumps({
        "target_kind": "standalone_windows", "domain_joined": False,
        "protocols": ["smb"], "services": ["smb"], "privilege": "admin",
        "external_products": [], "safe_categories": ["inventory"],
    }), encoding="utf-8")
    output = tmp_path / "report.json"

    assert main(["--modules", str(modules), "--fixture", str(fixture), "--json", str(output)]) == 0
    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["offline_only"] is True
    assert payload["records"][0]["classification"] == "live"
    text = capsys.readouterr().out
    assert "DRY-RUN ONLY" in text
    assert "live=1" in text
    assert "enum-shares" in render_validation_report(payload)
