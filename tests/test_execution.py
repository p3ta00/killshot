import subprocess
import tempfile
import unittest
from pathlib import Path

from killshot_execution import ExecutionRequest, NetExecProvider
from killshot_nxc_catalog import discover_nxc_modules


class NetExecProviderResultTests(unittest.TestCase):
    def test_preserves_stdout_and_stderr_separately(self):
        def run(_argv, **_kwargs):
            return subprocess.CompletedProcess([], 7, stdout="payload\n", stderr="warning\n")

        result = NetExecProvider(run, lambda _local, _remote: None).execute(
            ExecutionRequest(command="whoami")
        )

        self.assertEqual(result.stdout, "payload\n")
        self.assertEqual(result.stderr, "warning\n")
        self.assertEqual(result.returncode, 7)

    def test_normalizes_combined_output_with_an_injected_normalizer(self):
        def run(_argv, **_kwargs):
            return subprocess.CompletedProcess([], 0, stdout="payload\n", stderr="warning\n")

        result = NetExecProvider(
            run,
            lambda _local, _remote: None,
            normalize=lambda text: text.upper().strip(),
        ).execute(ExecutionRequest(command="whoami"))

        self.assertEqual(result.normalized_output, "PAYLOAD\nWARNING")
        self.assertEqual(result.output, result.normalized_output)
        self.assertEqual(result.stdout, "payload\n")
        self.assertEqual(result.stderr, "warning\n")


class NxcModuleCatalogTests(unittest.TestCase):
    def test_discovers_metadata_without_importing_module_code(self):
        source = '''
raise RuntimeError("must not import")
class NXCModule:
    name = "sample"
    description = "Offline sample"
    supported_protocols = ["smb", "ldap"]
    def options(self, context, module_options):
        """FLAG  Enable sample behavior\nCOUNT Number of items"""
'''
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.py"
            path.write_text(source, encoding="utf-8")
            modules = discover_nxc_modules([Path(tmp)])

        self.assertEqual(modules["sample"].description, "Offline sample")
        self.assertEqual(modules["sample"].supported_protocols, ("smb", "ldap"))
        self.assertIn("FLAG", modules["sample"].options_help)


if __name__ == "__main__":
    unittest.main()
