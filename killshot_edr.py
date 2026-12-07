#!/usr/bin/env python3
"""Detection-only reporting for authorized Killshot lab executions."""

from __future__ import annotations

import base64
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import re
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from killshot_ops import OpsError


class EDRReporter:
    def __init__(self, cli):
        self.cli = cli
        self.args = cli.args

    def _command(self, command: str, *, timeout: int = 30) -> str:
        if self.args.protocol == "winrm":
            stdout, stderr, returncode = self.cli._winrm_execute(command, timeout=timeout)
            if returncode:
                raise OpsError(f"EDR query failed: {stderr.strip()}")
            return self.cli._clean(stdout)
        return self.cli._execute_netexec(command)

    @staticmethod
    def parse_defender_events(text: str) -> list[dict[str, str]]:
        events = []
        for block in re.split(r"(?=Event\[\d+\])", text.replace("\x00", "")):
            if not block.startswith("Event["):
                continue

            def field(label: str) -> str:
                match = re.search(rf"(?m)^\s*{re.escape(label)}:\s*(.*?)\s*$", block)
                return match.group(1).strip() if match else ""

            event_id = field("Event ID")
            if event_id not in {"1116", "1117"}:
                continue
            events.append({
                "event_id": event_id,
                "date": field("Date"),
                "name": field("Name"),
                "path": field("Path"),
                "action": field("Action"),
                "process": field("Process Name"),
            })
        return events

    def defender_events(self, minutes: int) -> list[dict[str, str]]:
        milliseconds = minutes * 60 * 1000
        log_name = "Microsoft-Windows-Windows Defender/Operational"
        xpath = (
            "*[System[(EventID=1116 or EventID=1117) and "
            f"TimeCreated[timediff(@SystemTime) <= {milliseconds}]]]"
        )
        command = (
            f'wevtutil qe "{log_name}" /q:"{xpath}" '
            "/c:20 /rd:true /f:text"
        )
        return self.parse_defender_events(self._command(command))

    def hostname(self) -> str:
        lines = [line.strip() for line in self._command("hostname").splitlines() if line.strip()]
        if not lines:
            raise OpsError("could not determine the target hostname for Elastic reporting")
        hostname = lines[-1]
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", hostname):
            raise OpsError("target returned an invalid hostname for Elastic reporting")
        return hostname

    def elastic_config(self) -> tuple[str, str, str] | None:
        values = {}
        config_path = Path(
            os.environ.get("KILLSHOT_EDR_CONFIG", Path.home() / "edr-lab" / ".env")
        ).expanduser()
        if config_path.is_file():
            for line in config_path.read_text(encoding="utf-8").splitlines():
                if line and not line.startswith("#") and "=" in line:
                    key, value = line.split("=", 1)
                    values[key] = value
        url = os.environ.get("KILLSHOT_ELASTICSEARCH_URL", values.get("ELASTICSEARCH_URL", ""))
        if not url:
            return None
        username = os.environ.get("KILLSHOT_ELASTIC_USER", values.get("ELASTIC_USER", "elastic"))
        password = os.environ.get("KILLSHOT_ELASTIC_PASSWORD", values.get("ELASTIC_PASSWORD", ""))
        return url.rstrip("/"), username, password

    def elastic_request(self, url: str, username: str, password: str, body: dict) -> dict | None:
        token = base64.b64encode(f"{username}:{password}".encode()).decode()
        request = Request(
            url,
            data=json.dumps(body).encode(),
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
                "Authorization": f"Basic {token}",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=30) as response:
                return json.load(response)
        except HTTPError as exc:
            if exc.code == 404:
                return None
            detail = exc.read().decode(errors="replace")[:500]
            raise OpsError(f"Elastic alert query returned {exc.code}: {detail}") from exc

    @staticmethod
    def parse_elastic_events(result: dict | None, hostname: str) -> list[dict[str, object]]:
        events = []
        for hit in (result or {}).get("hits", {}).get("hits", []):
            source = hit.get("_source", {})
            if source.get("host", {}).get("name", "").lower() != hostname.lower():
                continue
            process = source.get("process", {})
            alert_rule = source.get("kibana.alert.rule", {})
            events.append({
                "timestamp": source.get("@timestamp", ""),
                "rule": alert_rule.get("name") or source.get("rule", {}).get("name", ""),
                "event_code": source.get("event", {}).get("code", ""),
                "message": source.get("message", ""),
                "process": process.get("name", ""),
                "executable": process.get("executable", ""),
            })
        return events

    def elastic_events(self, minutes: int) -> tuple[list[dict[str, object]], list[str]]:
        config = self.elastic_config()
        if config is None:
            return [], ["Elastic reporting is not configured; set KILLSHOT_ELASTICSEARCH_URL"]
        url, username, password = config
        hostname = self.hostname()
        body = {
            "size": 50,
            "sort": [{"@timestamp": {"order": "desc"}}],
            "query": {"range": {"@timestamp": {"gte": f"now-{minutes}m"}}},
        }
        events = []
        errors = []
        for index in (".alerts-security.alerts-default", "logs-endpoint.alerts-default"):
            try:
                result = self.elastic_request(f"{url}/{index}/_search", username, password, body)
                events.extend(self.parse_elastic_events(result, hostname))
            except OpsError as exc:
                errors.append(str(exc))
        events.sort(key=lambda event: event["timestamp"], reverse=True)
        return events, errors

    def collect(self, minutes: int) -> dict[str, object]:
        errors = []
        try:
            defender = self.defender_events(minutes)
        except (OpsError, OSError) as exc:
            defender = []
            errors.append(str(exc))
        elastic, elastic_errors = self.elastic_events(minutes)
        errors.extend(elastic_errors)
        return {
            "generated": datetime.now(timezone.utc).isoformat(),
            "target": self.args.target,
            "module": self.args.module,
            "lookback_minutes": minutes,
            "payload_behavior_changed": False,
            "defender": defender,
            "elastic": elastic,
            "errors": errors,
        }

    def present(self, report: dict[str, object]) -> Path:
        result_dir = Path.home() / "killshot" / "results" / self.args.target
        result_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        module = re.sub(r"[^A-Za-z0-9_.-]", "-", self.args.module) or "module"
        path = result_dir / f"edr-{module}-{time.strftime('%Y%m%d-%H%M%S')}.json"
        path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        path.chmod(0o600)
        defender = report["defender"]
        elastic = report["elastic"]
        self.cli.output(
            f"[*] EDR report: {len(defender)} Defender event(s), "
            f"{len(elastic)} Elastic alert(s) in {report['lookback_minutes']}m"
        )
        for event in defender:
            self.cli.output(
                f"[!] Defender {event['name']}: {event['path']} "
                f"[{event['action'] or 'detected'}]"
            )
        for event in elastic:
            self.cli.output(
                f"[!] Elastic {event['event_code'] or 'alert'}: {event['message']} "
                f"({event['process'] or 'unknown process'})"
            )
        for error in report["errors"]:
            self.cli.output(f"[!] EDR collection warning: {error}")
        self.cli.output(f"[+] EDR report saved: {path}")
        return path


def run_with_edr_report(cli) -> int:
    started = time.time()
    cli.output("[*] EDR detection reporting enabled; payload behavior is unchanged")
    try:
        return cli.run()
    finally:
        elapsed = time.time() - started
        minutes = max(5, math.ceil(elapsed / 60) + 2)
        time.sleep(10)
        try:
            reporter = EDRReporter(cli)
            reporter.present(reporter.collect(minutes))
        except Exception as exc:
            cli.output(f"[!] EDR report failed: {exc}")
