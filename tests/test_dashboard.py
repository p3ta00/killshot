import json
import tempfile
import unittest
from pathlib import Path
from urllib.request import Request, urlopen

from killshot_dashboard import (
    DashboardState,
    create_server,
    parse_adenum_html,
    parse_privesccheck_csv,
)


class DashboardParserTests(unittest.TestCase):
    def test_privesccheck_csv_normalizes_a_finding(self):
        report = '''"Severity","Category","DisplayName","Description","Result","CheckId"\n"High","Services","Writable service binary","A low-privileged user can replace the service executable.","C:\\\\Program Files\\\\Acme\\\\svc.exe","SVC-001"\n'''
        findings = parse_privesccheck_csv(report, asset="WS01")
        self.assertEqual(len(findings), 1)
        finding = findings[0]
        self.assertEqual(finding["source_tool"], "PrivescCheck")
        self.assertEqual(finding["severity"], "high")
        self.assertEqual(finding["category"], "Services")
        self.assertEqual(finding["title"], "Writable service binary")
        self.assertEqual(finding["asset"], "WS01")
        self.assertEqual(finding["status"], "finding")
        self.assertIn("svc.exe", finding["evidence"])

    def test_adenum_html_preserves_sections_and_table_evidence(self):
        report = '''<!doctype html><html><body>
        <h2>Kerberos</h2><table><thead><tr><th>Account</th><th>Issue</th><th>Risk</th></tr></thead>
        <tbody><tr><td>svc_sql</td><td>RC4 permitted</td><td>Medium</td></tr></tbody></table>
        </body></html>'''
        findings = parse_adenum_html(report, asset="corp.example")
        self.assertEqual(len(findings), 1)
        finding = findings[0]
        self.assertEqual(finding["source_tool"], "Invoke-ADEnum")
        self.assertEqual(finding["category"], "Kerberos")
        self.assertEqual(finding["severity"], "medium")
        self.assertEqual(finding["asset"], "corp.example")
        self.assertEqual(finding["evidence_fields"]["Account"], "svc_sql")
        self.assertIn("RC4 permitted", finding["title"])


class KillshotIntegrationTests(unittest.TestCase):
    def test_shell_dispatches_dashboard_command(self):
        shell = Path(__file__).resolve().parents[1] / "killshot.sh"
        text = shell.read_text(encoding="utf-8")
        self.assertIn("dashboard|report)", text)
        self.assertIn("killshot_dashboard.py", text)
        self.assertIn("killshot dashboard", text)


class DashboardApiTests(unittest.TestCase):
    def setUp(self):
        self.state = DashboardState()
        self.server = create_server("127.0.0.1", 0, self.state)
        import threading
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def test_import_api_and_state_round_trip(self):
        body = json.dumps({
            "tool": "PrivescCheck",
            "asset": "WS01",
            "filename": "report.csv",
            "content": '"Severity","Category","DisplayName","Result"\n"High","Services","Writable service","svc.exe"\n',
        }).encode()
        req = Request(self.base + "/api/import", data=body, method="POST", headers={"Content-Type": "application/json"})
        with urlopen(req, timeout=3) as response:
            imported = json.load(response)
        self.assertEqual(imported["imported"], 1)

        with urlopen(self.base + "/api/state", timeout=3) as response:
            state = json.load(response)
        self.assertEqual(state["summary"]["total"], 1)
        self.assertEqual(state["findings"][0]["source_tool"], "PrivescCheck")

    def test_dashboard_has_required_tabs(self):
        with urlopen(self.base + "/", timeout=3) as response:
            page = response.read().decode()
        for label in ("Engagement", "Host findings", "AD findings", "Attack paths", "Loot & evidence"):
            self.assertIn(label, page)


if __name__ == "__main__":
    unittest.main()
