import os
import stat
import tempfile
import unittest

import gen_nim_runner
import gen_runner
import gen_stager


class StagerGeneratorTests(unittest.TestCase):
    def test_rejects_invalid_digest(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.assertRaises(ValueError):
                gen_stager.generate(
                    "http://127.0.0.1/runner.exe",
                    "http://127.0.0.1/payload.enc",
                    os.path.join(tmpdir, "stager.ps1"),
                    runner_sha256="not-a-digest",
                )

    def test_raw_runner_and_hashes_are_embedded(self):
        runner_hash = "a" * 64
        implant_hash = "b" * 64
        with tempfile.TemporaryDirectory() as tmpdir:
            output = os.path.join(tmpdir, "stager.ps1")
            gen_stager.generate(
                "http://127.0.0.1/runner.exe",
                "http://127.0.0.1/payload.enc",
                output,
                runner_sha256=runner_hash,
                implant_sha256=implant_hash,
                runner_xor=False,
            )
            with open(output, encoding="utf-8") as stream:
                generated = stream.read()
            self.assertIn(runner_hash, generated)
            self.assertIn(implant_hash, generated)
            self.assertNotIn(" -bxor 90", generated)

    def test_encoded_runner_is_decoded(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            output = os.path.join(tmpdir, "stager.ps1")
            gen_stager.generate(
                "http://127.0.0.1/runner.dat",
                "http://127.0.0.1/payload.enc",
                output,
                runner_xor=True,
            )
            with open(output, encoding="utf-8") as stream:
                self.assertIn(" -bxor 90", stream.read())

    def test_inline_renderer_has_hashes_and_no_file_writes(self):
        digest = "a" * 64
        script = gen_stager.render_inline("http://127.0.0.1/payload.enc", digest)
        self.assertIn(digest, script)
        self.assertIn("http://127.0.0.1/payload.enc", script)
        self.assertIn("Add-Type -TypeDefinition", script)
        self.assertIn("::SelfInject", script)
        self.assertIn("::Decode", script)
        self.assertNotIn("WriteAllBytes", script)
        self.assertNotIn("runner.exe", script)
        self.assertNotIn("function dummy", script)

    def test_inline_renderer_is_polymorphic(self):
        first = gen_stager.render_inline("http://127.0.0.1/payload.enc", "a" * 64)
        second = gen_stager.render_inline("http://127.0.0.1/payload.enc", "a" * 64)
        self.assertNotEqual(first, second)

    def test_amsi_v5_uses_valid_special_variable_names(self):
        script = gen_stager.gen_amsi_bypass_v5()
        for name in ("${::}", "${+}", "${-}", "${*}"):
            self.assertIn(name, script)
        self.assertNotIn("${;", script)


class NimRunnerGeneratorTests(unittest.TestCase):
    def test_nim_sources_are_polymorphic_and_preserve_execution_contract(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            first_path = os.path.join(tmpdir, "first.nim")
            second_path = os.path.join(tmpdir, "second.nim")
            gen_nim_runner.generate(first_path)
            gen_nim_runner.generate(second_path)
            with open(first_path, encoding="utf-8") as stream:
                first = stream.read()
            with open(second_path, encoding="utf-8") as stream:
                second = stream.read()
            self.assertNotEqual(first, second)
            self.assertIn("base64.decode", first)
            self.assertIn("payload SHA-256 mismatch", first)
            self.assertIn("33554432", first)
            self.assertIn("0x00010000", first)
            self.assertIn("0x20", first)
            self.assertIn("nim-runner-self-test-ok", first)


class RunnerGeneratorTests(unittest.TestCase):
    def test_generated_runner_has_bounded_verified_downloads(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            output = os.path.join(tmpdir, "runner.go")
            gen_runner.generate(output)
            with open(output, encoding="utf-8") as stream:
                generated = stream.read()
            self.assertIn("io.LimitReader", generated)
            self.assertIn("64 << 20", generated)
            self.assertIn("SHA-256 mismatch", generated)
            self.assertIn("30 * time.Second", generated)
            self.assertIn('flag.Bool("self"', generated)
            self.assertIn("without telemetry patching or remote injection", generated)
            self.assertIn("-sha256 is required for remote payloads", generated)
            self.assertIn("VirtualProtect returned 0", generated)
            self.assertIn("CreateThread returned 0", generated)
            self.assertIn("WaitForSingleObject failed", generated)
            self.assertIn("os.Exit(2)", generated)

    def test_incomplete_bundled_go_is_skipped(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            go_dir = os.path.join(tmpdir, "go", "bin")
            os.makedirs(go_dir)
            fake_go = os.path.join(go_dir, "go")
            with open(fake_go, "w", encoding="utf-8") as stream:
                stream.write("#!/bin/sh\nexit 1\n")
            os.chmod(fake_go, stat.S_IRUSR | stat.S_IWUSR | stat.S_IXUSR)
            self.assertNotEqual(gen_runner.find_go(tmpdir), fake_go)


class ArtifactPermissionTests(unittest.TestCase):
    def test_encoded_tool_artifacts_are_private(self):
        import subprocess
        from unittest.mock import patch
        import killshot

        with tempfile.TemporaryDirectory() as tmpdir:
            executable = os.path.join(tmpdir, "tool.exe")
            with open(executable, "wb") as stream:
                stream.write(b"tool")
            output = os.path.join(tmpdir, "tool.enc")
            with patch.object(killshot, "find_donut_python", return_value="python3"):
                with patch.object(killshot.subprocess, "run") as run:
                    run.return_value = subprocess.CompletedProcess([], 0, stdout="OK 0", stderr="")
                    self.assertTrue(killshot.generate(
                        "Rubeus", "", output, tmpdir, exe_path=executable,
                    ))
            self.assertEqual(os.stat(output).st_mode & 0o777, 0o600)
            self.assertEqual(os.stat(output.replace(".enc", ".dat")).st_mode & 0o777, 0o600)


class SafeExecutionDefaultsTests(unittest.TestCase):
    def test_donut_fails_closed_and_sliver_disables_bypass_features(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "killshot.py"), encoding="utf-8") as stream:
            generator = stream.read()
        with open(os.path.join(root, "killshot.sh"), encoding="utf-8") as stream:
            wrapper = stream.read()
        self.assertIn("bypass=2", generator)
        self.assertIn("--shellcode-bypass 1", wrapper)
        self.assertIn("--shellcode-exitopt 3", wrapper)


if __name__ == "__main__":
    unittest.main()
