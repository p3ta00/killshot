import unittest

from killshot import POTATOES, TOOLS
from killshot_module_specs import (
    ModuleSpecError, TOOL_MODULE_SPECS, get_tool_module_spec, parse_assignments,
)


class ModuleSpecTests(unittest.TestCase):
    def test_every_donut_tool_and_potato_has_a_spec(self):
        expected = {name.lower() for name in (*TOOLS.keys(), *POTATOES.keys())}
        self.assertEqual(expected, set(TOOL_MODULE_SPECS))

    def test_named_variables_render(self):
        spec = get_tool_module_spec("seatbelt")
        self.assertEqual(
            spec.render(parse_assignments(["group=system", "extra=-full"])),
            "-group=system -full",
        )

    def test_required_variable_is_enforced(self):
        with self.assertRaisesRegex(ModuleSpecError, "missing required variable"):
            get_tool_module_spec("ligolo-agent").render({})

    def test_raw_args_override_named_variables(self):
        rendered = get_tool_module_spec("mimikatz").render({}, "token::elevate exit")
        self.assertEqual(rendered, "token::elevate exit")

    def test_mimikatz_has_native_result_capture(self):
        spec = get_tool_module_spec("mimikatz")
        self.assertEqual(spec.result_file, r"C:\Windows\Temp\killshot-mimikatz.log")
        self.assertIn('"log C:\\Windows\\Temp\\killshot-mimikatz.log"', spec.render({}))

    def test_fileless_result_modules_do_not_create_target_logs(self):
        for name, command in (("mimikatz", "lsadump::sam exit"), ("godpotato", "whoami"), ("sweetpotato", "whoami")):
            with self.subTest(name=name):
                spec = get_tool_module_spec(name)
                rendered = spec.render({"command": command}, fileless=True)
                self.assertIn(command, rendered)
                self.assertNotIn(spec.result_file, rendered)
                self.assertNotIn(" > ", rendered)

    def test_godpotato_redirects_and_captures_command_output(self):
        spec = get_tool_module_spec("godpotato")
        rendered = spec.render({"command": "whoami"})
        self.assertEqual(spec.result_file, r"C:\Windows\Temp\killshot-godpotato.txt")
        self.assertIn("whoami > C:\\Windows\\Temp\\killshot-godpotato.txt 2>&1", rendered)

    def test_sweetpotato_uses_efsrpc_and_captures_output(self):
        self.assertIn("-e EfsRpc", POTATOES["SweetPotato"]["cmd_template"])
        spec = get_tool_module_spec("sweetpotato")
        rendered = spec.render({"command": "whoami"})
        self.assertEqual(spec.result_file, r"C:\Windows\Temp\killshot-sweetpotato.txt")
        self.assertIn("whoami > C:\\Windows\\Temp\\killshot-sweetpotato.txt 2>&1", rendered)

    def test_sweetpotato_uses_native_cmd_and_validates_child_completion(self):
        template = POTATOES["SweetPotato"]["cmd_template"]
        self.assertIn(r"C:\Windows\System32\cmd.exe", template)
        self.assertIn("/d /c {cmd}", template)
        spec = get_tool_module_spec("sweetpotato")
        self.assertIn("Process created, enjoy!", spec.success_patterns)
        self.assertIn("Child exit code:", spec.failure_patterns)

    def test_potato_outcome_signatures_are_loaded(self):
        sigma = get_tool_module_spec("sigmapotato")
        self.assertIn("ConnectNamedPipe timeout", sigma.failure_patterns)
        self.assertIn(r"NT AUTHORITY\SYSTEM", sigma.success_patterns)
        notify = get_tool_module_spec("printnotifypotato")
        self.assertIn("No token is alive", notify.failure_patterns)

    def test_unknown_variable_is_rejected(self):
        with self.assertRaisesRegex(ModuleSpecError, "unknown variable"):
            get_tool_module_spec("seatbelt").render({"bogus": "value"})


if __name__ == "__main__":
    unittest.main()
