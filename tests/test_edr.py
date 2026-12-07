import argparse
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from killshot_cli import main, parse_args
from killshot_edr import EDRReporter, run_with_edr_report
from killshot_ops import OpsError


class EDRTests(unittest.TestCase):
    def test_parser_accepts_edr_flag(self):
        args = parse_args([
            "winrm", "192.0.2.10", "-u", "root", "-M", "sliver", "--edr",
        ])
        self.assertTrue(args.edr)
        self.assertFalse(parse_args(["-M", "sliver"]).edr)

    def test_edr_requires_protocol_and_module(self):
        output = io.StringIO()
        with patch("sys.stdout", output):
            result = main(["-M", "sliver", "--edr"])
        self.assertEqual(result, 1)
        self.assertIn("--edr requires protocol mode and -M MODULE", output.getvalue())

    def test_defender_event_parser_extracts_detection_fields(self):
        text = """Event[0]\r
  Event ID: 1117\r
  Date: 2026-11-09T20:12:10.9440000Z\r
  Name: Virus:DOS/EICAR_Test_File\r
  Path: file:_C:\\Lab\\eicar.com\r
  Process Name: C:\\Windows\\System32\\OpenSSH\\sftp-server.exe\r
  Action: Quarantine\r
"""
        events = EDRReporter.parse_defender_events(text)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["event_id"], "1117")
        self.assertEqual(events[0]["name"], "Virus:DOS/EICAR_Test_File")
        self.assertEqual(events[0]["action"], "Quarantine")
        self.assertEqual(events[0]["path"], "file:_C:\\Lab\\eicar.com")

    def test_elastic_parser_matches_host_and_alert_rule(self):
        result = {
            "hits": {"hits": [{
                "_source": {
                    "@timestamp": "2026-11-10T04:14:56.690Z",
                    "host": {"name": "desktop-s4cs9v8"},
                    "kibana.alert.rule": {"name": "Memory Threat Prevention"},
                    "event": {"code": "shellcode_thread"},
                    "message": "Memory Threat Prevention Alert: Shellcode Injection",
                    "process": {"name": "wsmprovhost.exe", "executable": "C:\\Windows\\wsmprovhost.exe"},
                }
            }]}
        }
        events = EDRReporter.parse_elastic_events(result, "DESKTOP-S4CS9V8")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["rule"], "Memory Threat Prevention")
        self.assertEqual(events[0]["event_code"], "shellcode_thread")

    def test_edr_wrapper_preserves_result_and_reports(self):
        args = argparse.Namespace(protocol="winrm", target="192.0.2.10", module="sliver")
        output = []

        class FakeCLI:
            def run(self):
                return 0

        cli = FakeCLI()
        cli.args = args
        cli.output = output.append
        report = {"lookback_minutes": 5}
        with patch("killshot_edr.time.sleep"), patch("killshot_edr.EDRReporter") as reporter_type:
            reporter = reporter_type.return_value
            reporter.collect.return_value = report
            result = run_with_edr_report(cli)
        self.assertEqual(result, 0)
        reporter.collect.assert_called_once_with(5)
        reporter.present.assert_called_once_with(report)
        self.assertIn("payload behavior is unchanged", output[0])

    def test_edr_wrapper_preserves_original_failure(self):
        output = []

        class FakeCLI:
            args = argparse.Namespace(protocol="winrm", target="192.0.2.10", module="sliver")

            def run(self):
                raise OpsError("original failure")

        FakeCLI.output = output.append
        with patch("killshot_edr.time.sleep"), patch("killshot_edr.EDRReporter") as reporter_type:
            reporter_type.return_value.collect.return_value = {"lookback_minutes": 5}
            with self.assertRaisesRegex(OpsError, "original failure"):
                run_with_edr_report(FakeCLI())
        reporter_type.return_value.present.assert_called_once()

    def test_present_writes_private_json_report(self):
        output = []
        args = argparse.Namespace(protocol="winrm", target="192.0.2.10", module="sliver")

        class FakeCLI:
            def __init__(self):
                self.args = args
                self.output = output.append

        report = {
            "generated": "2026-11-10T00:00:00+00:00",
            "target": args.target,
            "module": args.module,
            "lookback_minutes": 5,
            "payload_behavior_changed": False,
            "defender": [],
            "elastic": [],
            "errors": [],
        }
        with tempfile.TemporaryDirectory() as tmp, patch("killshot_edr.Path.home", return_value=Path(tmp)):
            path = EDRReporter(FakeCLI()).present(report)
            saved = json.loads(path.read_text(encoding="utf-8"))
            self.assertFalse(saved["payload_behavior_changed"])
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)


if __name__ == "__main__":
    unittest.main()
