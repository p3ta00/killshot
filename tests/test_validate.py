from pathlib import Path
import subprocess
import unittest

from killshot_validate import MODULE_ORDER, classify


class ValidationTests(unittest.TestCase):
    def test_winpeas_is_last(self):
        self.assertEqual(MODULE_ORDER[-1], "winpeas")

    def test_success(self):
        self.assertEqual(classify("seatbelt", 0, "Seatbelt completed"), 0)

    def test_environment_skip(self):
        self.assertEqual(classify("sharphound", 1, "unable to get current domain"), 2)

    def test_transport_failure_is_inconclusive(self):
        self.assertEqual(
            classify("sweetpotato", 1, "Bad HTTP response returned from the server. Code: 400"),
            2,
        )

    def test_successful_native_transport_text_is_not_a_transport_skip(self):
        self.assertEqual(classify("sqlrecon", 0, "SQL server: no route to host"), 0)

    def test_printspoofer_no_output_is_an_unsupported_platform_skip(self):
        self.assertEqual(classify("printspoofer", 1, "printspoofer produced no output"), 2)

    def test_sweetpotato_missing_result_is_an_artifact_skip(self):
        self.assertEqual(
            classify("sweetpotato", 1, "sweetpotato did not create its expected result file"),
            2,
        )

    def test_detached_tunnel_requires_an_established_connection(self):
        from killshot_validate import connection_present

        connected = "ESTAB 0 0 [::ffff:192.168.1.40]:11601 [::ffff:192.168.1.144]:49850"
        listening = "LISTEN 0 4096 0.0.0.0:11601 0.0.0.0:*"
        self.assertTrue(connection_present("192.168.1.40:11601", connected))
        self.assertFalse(connection_present("192.168.1.40:11601", listening))

    def test_failure(self):
        self.assertEqual(classify("seatbelt", 1, "runner failed"), 1)

    def test_lab_setup_is_skipped(self):
        self.assertEqual(classify("lab-setup", 0, "already configured"), 2)

    def test_full_validation_never_executes_lab_setup(self):
        from unittest.mock import patch

        from killshot_validate import main
        with patch("killshot_validate.run_module") as run:
            with patch("killshot_validate.write_log") as log:
                with patch("sys.argv", ["killshot_validate.py", "--modules", "lab-setup"]):
                    self.assertEqual(main(), 0)
        run.assert_not_called()
        log.assert_called_once_with(
            "lab-setup", "SKIP: lab-setup is intentionally not executed during validation.\n"
        )

    def test_ligolo_proxy_is_started_and_stopped_automatically(self):
        from unittest.mock import MagicMock, patch

        from killshot_validate import main
        process = MagicMock()
        with patch("killshot_validate.start_ligolo", return_value=process) as start:
            with patch("killshot_validate.run_module", return_value=(0, "1.0s")) as run:
                with patch("killshot_validate.wait_for_connection", return_value=True):
                    with patch("sys.argv", ["killshot_validate.py", "--modules", "ligolo-agent"]):
                        self.assertEqual(main(), 0)
        start.assert_called_once_with(11601)
        self.assertEqual(run.call_args.args[1].ligolo_connect, "192.168.1.40:11601")
        process.terminate.assert_called_once_with()
        process.wait.assert_called_once_with(timeout=5)

    def test_unavailable_ligolo_proxy_writes_a_current_skip_log(self):
        from unittest.mock import patch
        import tempfile

        from killshot_validate import main
        with tempfile.TemporaryDirectory() as tmp:
            with patch("killshot_validate.Path.home", return_value=Path(tmp)):
                with patch("killshot_validate.start_ligolo", return_value=None):
                    with patch("killshot_validate.run_module") as run:
                        with patch("sys.argv", ["killshot_validate.py", "--modules", "ligolo-agent"]):
                            self.assertEqual(main(), 0)
            run.assert_not_called()
            log = Path(tmp) / "killshot/results/validation/ligolo-agent.log"
            self.assertIn("SKIP: could not start ligolo-proxy", log.read_text())

    def test_timeout_logs_bytes_without_crashing(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        import tempfile

        from killshot_validate import run_module
        args = SimpleNamespace(
            protocol="winrm", target="192.0.2.10", username="root", password="secret",
            local_auth=True, lhost="", http_port=0, timeout=1,
            chisel_server="192.0.2.20:8081", ligolo_connect="",
        )
        error = subprocess.TimeoutExpired(["killshot"], 1, output=b"out", stderr=b"err")
        with tempfile.TemporaryDirectory() as tmp:
            with patch("killshot_validate.subprocess.run", side_effect=error):
                with patch("killshot_validate.Path.home", return_value=Path(tmp)):
                    status, _elapsed = run_module("seatbelt", args)
            self.assertEqual(status, 1)
            self.assertEqual(
                (Path(tmp) / "killshot/results/validation/seatbelt.log").read_text(),
                "outerr",
            )

    def test_wrapper_consumes_validate_subcommand(self):
        wrapper = Path(__file__).resolve().parents[1] / "killshot.sh"
        result = subprocess.run(
            ["bash", str(wrapper), "validate", "--help"],
            capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--modules", result.stdout)


if __name__ == "__main__":
    unittest.main()
