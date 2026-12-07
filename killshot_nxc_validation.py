"""Offline planner for static and explicitly gated NetExec module validation.

This module never imports NetExec modules, opens sockets, or executes generated
commands.  ``dry_run_commands`` are inert review artifacts containing a target
placeholder.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

from killshot_nxc_catalog import classify_nxc_module_path, discover_nxc_modules


@dataclass(frozen=True)
class FixtureCapabilities:
    target_kind: str
    domain_joined: bool
    protocols: frozenset[str]
    services: frozenset[str]
    privilege: str
    external_products: frozenset[str]
    safe_categories: frozenset[str]

    @classmethod
    def from_mapping(cls, value: dict[str, object]) -> "FixtureCapabilities":
        required = {"target_kind", "domain_joined", "protocols", "services", "privilege"}
        missing = sorted(required - value.keys())
        if missing:
            raise ValueError(f"fixture missing required fields: {', '.join(missing)}")
        privilege = str(value["privilege"]).lower()
        if privilege not in {"low", "admin"}:
            raise ValueError("fixture privilege must be 'low' or 'admin'")
        return cls(
            target_kind=str(value["target_kind"]),
            domain_joined=bool(value["domain_joined"]),
            protocols=frozenset(str(item).lower() for item in value["protocols"]),
            services=frozenset(str(item).lower() for item in value["services"]),
            privilege=privilege,
            external_products=frozenset(str(item).lower() for item in value.get("external_products", [])),
            safe_categories=frozenset(str(item).lower() for item in value.get("safe_categories", [])),
        )


# Ordered: the most safety-significant match wins. These are deliberately broad.
_BLOCKED_PATTERNS = (
    ("credential-dumping", ("lsass", "sam", "ntds", "dump", "hash", "secrets", "mimikatz", "nanodump")),
    ("destructive", ("remove", "delete", "wipe", "purge", "encrypt", "shutdown")),
    ("coercion", ("petitpotam", "coerce", "dfscoerce", "printerbug", "shadowcoerce")),
    ("persistence", ("runasppl", "persist", "backdoor", "scheduled-task", "startup")),
    ("exploitation", ("zerologon", "exploit", "ms17", "no-pac", "nopac")),
    ("security-control-change", ("disable", "tamper", "defender", "firewall", "uac-bypass", "amsi-bypass")),
)
_BLOCKED_MODULES = {
    "printnightmare": "exploitation",
    "smbghost": "exploitation",
    "gpp_password": "credential-dumping",
    "security-questions": "credential-dumping",
    "ntlm_reflection": "coercion",
    "install_elevated": "privilege-escalation",
    "slinky": "persistence",
    "uac": "security-control-change",
    "iis": "credential-dumping",
    "impersonate": "privilege-escalation",
    "pi": "process-injection",
    "powershell_history": "credential-dumping",
    "recyclebin": "sensitive-data-collection",
    "vnc": "credential-dumping",
}
_EXTERNAL_PRODUCTS = ("veeam", "wazuh", "vcenter", "mssql", "exchange", "teams", "putty", "keepass", "winscp", "rdcman")
_INVENTORY_MARKERS = ("enum", "inventory", "shares", "sessions", "users", "groups", "computers", "loggedon", "whoami")
_CONFIG_MARKERS = ("check", "audit", "policy", "config", "status")
_ADMIN_MARKERS = ("enum-av", "requires admin", "administrator", "local admin")
_DOMAIN_MARKERS = ("domain", "adcs", "ldap", "gmsa", "laps", "delegation", "trust", "dacl", "bloodhound")


def _contains(text: str, markers: tuple[str, ...]) -> bool:
    return any(marker in text for marker in markers)


def _category(name: str, description: str) -> str:
    if name.lower() in _BLOCKED_MODULES:
        return _BLOCKED_MODULES[name.lower()]
    text = f"{name} {description}".lower()
    for category, markers in _BLOCKED_PATTERNS:
        if _contains(text, markers):
            return category
    if _contains(text, _INVENTORY_MARKERS):
        return "inventory"
    if _contains(text, _CONFIG_MARKERS):
        return "configuration-read"
    return "unclassified"


def _requirements(name: str, description: str, protocols: set[str]) -> tuple[bool, bool, set[str]]:
    text = f"{name} {description}".lower()
    domain = "ldap" in protocols or _contains(text, _DOMAIN_MARKERS)
    admin = _contains(text, _ADMIN_MARKERS)
    products = {product for product in _EXTERNAL_PRODUCTS if product in text}
    # mssql is also a protocol; it remains an explicit external product requirement.
    return domain, admin, products


def build_validation_plan(
    module_paths: Iterable[Path], fixture: FixtureCapabilities
) -> dict[str, object]:
    """Build a deterministic, JSON-serializable plan using source parsing only."""
    records: list[dict[str, object]] = []
    for name, info in sorted(discover_nxc_modules(module_paths).items()):
        routing = classify_nxc_module_path(info.path)
        route = routing.route if routing is not None else "unavailable"
        protocols = {item.lower() for item in info.supported_protocols}
        category = _category(name, info.description)
        domain_required, admin_required, products = _requirements(name, info.description, protocols)
        reasons: list[str] = []

        blocked_categories = {item[0] for item in _BLOCKED_PATTERNS} | set(_BLOCKED_MODULES.values())
        blocked = category in blocked_categories
        if blocked:
            reasons.append(f"default-deny safety policy: {category}")
        available_protocols = sorted(protocols & fixture.protocols & fixture.services)
        if not available_protocols:
            reasons.append("no supported protocol available")
        if domain_required and not fixture.domain_joined:
            reasons.append("requires a domain-joined fixture")
        if admin_required and fixture.privilege != "admin":
            reasons.append("requires admin privilege")
        for product in sorted(products - fixture.external_products):
            reasons.append(f"requires external product: {product}")
        if category not in fixture.safe_categories and not blocked:
            reasons.append(f"category not in safe allowlist: {category}")

        capability_block = bool(reasons)
        classification = "blocked" if blocked else "skip" if capability_block else "live"
        live_eligible = classification == "live"
        commands = (
            [f"nxc {protocol} <TARGET> -M {name}" for protocol in available_protocols]
            if live_eligible else []
        )
        records.append({
            "module": name,
            "protocols": sorted(protocols),
            "route": route,
            "static": {
                "syntax": "pass",  # discovery requires a successful AST parse
                "options": "pass" if info.options_help.strip() else "missing",
            },
            "classification": classification,
            "live_eligible": live_eligible,
            "reasons": reasons,
            "dry_run_commands": commands,
            "category": category,
        })

    counts = {kind: sum(record["classification"] == kind for record in records) for kind in ("live", "skip", "blocked")}
    return {
        "schema_version": 1,
        "offline_only": True,
        "module_count": len(records),
        "counts": counts,
        "fixture": {
            "target_kind": fixture.target_kind,
            "domain_joined": fixture.domain_joined,
            "protocols": sorted(fixture.protocols),
            "services": sorted(fixture.services),
            "privilege": fixture.privilege,
            "external_products": sorted(fixture.external_products),
            "safe_categories": sorted(fixture.safe_categories),
        },
        "records": records,
    }


def render_validation_report(report: dict[str, object]) -> str:
    counts = report["counts"]
    assert isinstance(counts, dict)
    lines = [
        "NXC VALIDATION PLAN — DRY-RUN ONLY (no modules or network calls executed)",
        f"modules={report['module_count']} live={counts['live']} skip={counts['skip']} blocked={counts['blocked']}",
    ]
    for record in report["records"]:
        assert isinstance(record, dict)
        reasons = "; ".join(record["reasons"]) or "fixture and allowlist requirements satisfied"
        lines.append(f"{record['classification'].upper():7} {record['module']}: {reasons}")
        for command in record["dry_run_commands"]:
            lines.append(f"  dry-run: {command}")
    return "\n".join(lines)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build an offline all-module NXC validation plan")
    parser.add_argument("--modules", action="append", required=True, type=Path, help="NXC module directory/source root")
    parser.add_argument("--fixture", required=True, type=Path, help="fixture capability JSON")
    parser.add_argument("--json", dest="json_path", type=Path, help="write full JSON report")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    fixture_data = json.loads(args.fixture.read_text(encoding="utf-8"))
    fixture = FixtureCapabilities.from_mapping(fixture_data)
    report = build_validation_plan(args.modules, fixture)
    if args.json_path:
        args.json_path.parent.mkdir(parents=True, exist_ok=True)
        args.json_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(render_validation_report(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
