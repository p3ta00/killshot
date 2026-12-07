#!/usr/bin/env python3
"""Killshot local-first reporting dashboard for Windows and AD enumeration."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import threading
import webbrowser
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
DASHBOARD_HTML = ROOT / "killshot_dashboard.html"
VALID_SEVERITIES = {"critical", "high", "medium", "low", "info", "unknown"}

COVERAGE_GAPS = [
    {"priority": "P0", "area": "LDAP hardening", "gap": "Signing, channel binding, LDAPS certificate and per-DC divergence", "owner": "Invoke-ADEnum"},
    {"priority": "P0", "area": "Host vulnerability applicability", "gap": "Build, UBR, component, patch supersedence and mitigating-control correlation", "owner": "PrivescCheck"},
    {"priority": "P0", "area": "Evidence quality", "gap": "Explicit complete, denied, skipped, failed and indeterminate collector states", "owner": "Shared"},
    {"priority": "P1", "area": "Authentication protocols", "gap": "SMB signing, NTLM policy/use and Kerberos encryption posture", "owner": "Invoke-ADEnum"},
    {"priority": "P1", "area": "Identity control paths", "gap": "Effective ACL graph, deny handling, nested groups, GPO applicability and msDS-KeyCredentialLink", "owner": "Invoke-ADEnum"},
    {"priority": "P1", "area": "Windows LAPS", "gap": "Encrypted attributes, decryptors, history, DSRM backup and post-auth actions", "owner": "Invoke-ADEnum"},
    {"priority": "P1", "area": "Persistence inventory", "gap": "WMI subscriptions, IFEO, Winlogon, AppInit, SSPs, print providers and Active Setup", "owner": "PrivescCheck"},
    {"priority": "P2", "area": "Hybrid identity", "gap": "Entra Connect, Cloud Sync, PTA, federation and Graph-derived paths", "owner": "Invoke-ADEnum"},
    {"priority": "P2", "area": "Host inventory", "gap": "Shares, local groups, effective policy, audit health, networking and container state", "owner": "PrivescCheck"},
]


def _clean(value: Any) -> str:
    return str(value or "").strip().strip("\ufeff").strip('"').strip()


def _canonical_severity(value: str) -> str:
    value = _clean(value).lower()
    aliases = {"informational": "info", "warning": "medium", "moderate": "medium", "none": "info"}
    value = aliases.get(value, value)
    return value if value in VALID_SEVERITIES else "unknown"


def _fingerprint(source: str, asset: str, category: str, title: str, evidence: str) -> str:
    raw = "\x1f".join((source, asset, category, title, evidence)).encode("utf-8", "replace")
    return hashlib.sha256(raw).hexdigest()[:16]


def _field(row: dict[str, str], *names: str) -> str:
    lookup = {_clean(k).lower().replace(" ", ""): _clean(v) for k, v in row.items()}
    for name in names:
        value = lookup.get(name.lower().replace(" ", ""), "")
        if value:
            return value
    return ""


def parse_privesccheck_csv(content: str, asset: str = "") -> list[dict[str, Any]]:
    """Normalize a PrivescCheck CSV report without discarding raw evidence."""
    reader = csv.DictReader(io.StringIO(content.lstrip("\ufeff")), skipinitialspace=True)
    findings: list[dict[str, Any]] = []
    for index, raw_row in enumerate(reader, 1):
        row = {_clean(k): _clean(v) for k, v in raw_row.items() if k is not None}
        if not any(row.values()):
            continue
        title = _field(row, "DisplayName", "Title", "Name", "Check") or f"PrivescCheck result {index}"
        category = _field(row, "Category", "Group") or "Host Assessment"
        evidence = _field(row, "ResultRawString", "Result", "Evidence", "Data", "Output", "Value")
        description = _field(row, "Description", "Details", "Finding")
        severity = _canonical_severity(_field(row, "Severity", "Risk", "Level"))
        check_id = _field(row, "CheckId", "Id", "Check ID")
        status = "finding" if severity not in {"info", "unknown"} or evidence else "no_finding"
        finding = {
            "id": check_id or _fingerprint("PrivescCheck", asset, category, title, evidence),
            "source_tool": "PrivescCheck",
            "asset": asset or _field(row, "ComputerName", "Hostname", "Host") or "Unknown host",
            "category": category,
            "title": title,
            "severity": severity,
            "confidence": "high" if evidence else "low",
            "status": status,
            "description": description,
            "evidence": evidence,
            "evidence_fields": row,
            "remediation": _field(row, "Remediation", "Recommendation", "Fix"),
        }
        findings.append(finding)
    return findings


class _TableParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.heading = "AD Assessment"
        self._heading_tag = ""
        self._heading_data: list[str] = []
        self._in_table = False
        self._in_cell = False
        self._cell: list[str] = []
        self._row: list[str] = []
        self._rows: list[list[str]] = []
        self.tables: list[tuple[str, list[list[str]]]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag in {"h1", "h2", "h3", "h4", "caption"}:
            self._heading_tag, self._heading_data = tag, []
        elif tag == "table":
            self._in_table, self._rows = True, []
        elif self._in_table and tag == "tr":
            self._row = []
        elif self._in_table and tag in {"td", "th"}:
            self._in_cell, self._cell = True, []

    def handle_data(self, data: str) -> None:
        if self._heading_tag:
            self._heading_data.append(data)
        if self._in_cell:
            self._cell.append(data)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag == self._heading_tag:
            text = " ".join("".join(self._heading_data).split())
            if text:
                self.heading = text
            self._heading_tag = ""
        elif self._in_table and tag in {"td", "th"} and self._in_cell:
            self._row.append(" ".join("".join(self._cell).split()))
            self._in_cell = False
        elif self._in_table and tag == "tr":
            if any(self._row):
                self._rows.append(self._row)
        elif tag == "table" and self._in_table:
            self.tables.append((self.heading, self._rows))
            self._in_table = False


def parse_adenum_html(content: str, asset: str = "") -> list[dict[str, Any]]:
    """Normalize tabular Invoke-ADEnum HTML while preserving every column."""
    parser = _TableParser()
    parser.feed(content)
    findings: list[dict[str, Any]] = []
    for section, rows in parser.tables:
        if len(rows) < 2:
            continue
        headers = [cell or f"Column {i + 1}" for i, cell in enumerate(rows[0])]
        for index, values in enumerate(rows[1:], 1):
            fields = {headers[i]: values[i] if i < len(values) else "" for i in range(len(headers))}
            if not any(fields.values()):
                continue
            severity = "unknown"
            for key, value in fields.items():
                if key.lower() in {"severity", "risk", "level", "rating"}:
                    severity = _canonical_severity(value)
                    break
            issue = next((v for k, v in fields.items() if k.lower() in {"issue", "finding", "description", "risk", "name"} and v), "")
            subject = next((v for k, v in fields.items() if k.lower() in {"account", "object", "principal", "template", "computer", "host", "domain"} and v), "")
            title = " — ".join(part for part in (subject, issue) if part) or next(iter(fields.values())) or f"{section} result {index}"
            evidence = "; ".join(f"{k}: {v}" for k, v in fields.items() if v)
            findings.append({
                "id": _fingerprint("Invoke-ADEnum", asset, section, title, evidence),
                "source_tool": "Invoke-ADEnum",
                "asset": asset or "Unknown domain",
                "category": section,
                "title": title,
                "severity": severity,
                "confidence": "medium",
                "status": "finding",
                "description": issue,
                "evidence": evidence,
                "evidence_fields": fields,
                "remediation": "",
            })
    return findings


@dataclass
class DashboardState:
    findings: list[dict[str, Any]] = field(default_factory=list)
    reports: list[dict[str, Any]] = field(default_factory=list)
    operator: dict[str, Any] = field(default_factory=dict)
    lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def add_report(self, tool: str, filename: str, asset: str, content: str) -> int:
        if tool.lower().replace("-", "") in {"privesccheck", "privesc"}:
            normalized_tool = "PrivescCheck"
            parsed = parse_privesccheck_csv(content, asset)
        elif tool.lower().replace("-", "") in {"invokeadenum", "adenum"}:
            normalized_tool = "Invoke-ADEnum"
            parsed = parse_adenum_html(content, asset)
        else:
            raise ValueError("tool must be PrivescCheck or Invoke-ADEnum")
        report = {
            "tool": normalized_tool,
            "filename": filename,
            "asset": asset,
            "imported_at": datetime.now(timezone.utc).isoformat(),
            "finding_count": len(parsed),
            "raw": content,
        }
        with self.lock:
            known = {item["id"] for item in self.findings}
            self.findings.extend(item for item in parsed if item["id"] not in known)
            self.reports.append(report)
        return len(parsed)

    def snapshot(self) -> dict[str, Any]:
        with self.lock:
            findings = list(self.findings)
            reports = list(self.reports)
        severities = Counter(item["severity"] for item in findings)
        tools = Counter(item["source_tool"] for item in findings)
        return {
            "summary": {"total": len(findings), "severity": dict(severities), "tools": dict(tools), "reports": len(reports)},
            "findings": findings,
            "reports": reports,
            "coverage_gaps": COVERAGE_GAPS,
            "operator": self.operator,
        }


class DashboardHandler(BaseHTTPRequestHandler):
    state: DashboardState

    def log_message(self, fmt: str, *args: Any) -> None:
        return

    def _json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/state":
            self._json(200, self.state.snapshot())
            return
        if path == "/healthz":
            self._json(200, {"status": "ok"})
            return
        if path == "/":
            try:
                body = DASHBOARD_HTML.read_bytes()
            except OSError as exc:
                self._json(500, {"error": str(exc)})
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; connect-src 'self'")
            self.end_headers()
            self.wfile.write(body)
            return
        self._json(404, {"error": "not found"})

    def do_POST(self) -> None:
        if urlparse(self.path).path != "/api/import":
            self._json(404, {"error": "not found"})
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if size <= 0 or size > 50 * 1024 * 1024:
                raise ValueError("request must be between 1 byte and 50 MiB")
            payload = json.loads(self.rfile.read(size))
            imported = self.state.add_report(
                str(payload.get("tool", "")), str(payload.get("filename", "report")),
                str(payload.get("asset", "")), str(payload.get("content", "")),
            )
            self._json(200, {"imported": imported, "summary": self.state.snapshot()["summary"]})
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            self._json(400, {"error": str(exc)})


def create_server(host: str, port: int, state: DashboardState | None = None) -> ThreadingHTTPServer:
    active_state = state or DashboardState()
    handler = type("BoundDashboardHandler", (DashboardHandler,), {"state": active_state})
    return ThreadingHTTPServer((host, port), handler)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Killshot Windows + AD assessment dashboard")
    parser.add_argument("--bind", default="127.0.0.1", help="listen address (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8767)
    parser.add_argument("--privesc", action="append", default=[], type=Path, metavar="CSV")
    parser.add_argument("--adenum", action="append", default=[], type=Path, metavar="HTML")
    parser.add_argument("--asset", default="", help="host or domain associated with command-line imports")
    parser.add_argument("--case", type=Path, help="operator case JSON with targets and attack leads")
    parser.add_argument("--open", action="store_true", help="open the dashboard in the default browser")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    state = DashboardState()
    try:
        if args.case:
            state.operator = json.loads(args.case.read_text(encoding="utf-8"))
        for path in args.privesc:
            state.add_report("PrivescCheck", path.name, args.asset, path.read_text(encoding="utf-8-sig", errors="replace"))
        for path in args.adenum:
            state.add_report("Invoke-ADEnum", path.name, args.asset, path.read_text(encoding="utf-8-sig", errors="replace"))
        server = create_server(args.bind, args.port, state)
    except (OSError, ValueError) as exc:
        print(f"[-] {exc}")
        return 1
    url = f"http://{args.bind}:{server.server_port}"
    print(f"[+] Killshot dashboard: {url}")
    print("[*] Local-first: reports remain in memory and are not uploaded.")
    if args.open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[*] Dashboard stopped")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
