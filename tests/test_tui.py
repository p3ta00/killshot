import tempfile
from pathlib import Path
import unittest

from textual.widgets import Input, Select

from killshot_ops import ProfileStore
from killshot_tui import CredentialModal, KillshotApp, ModuleModal, TargetModal


class TuiBenchTests(unittest.IsolatedAsyncioTestCase):
    async def test_small_terminal_add_modules_and_priority_quit(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = ProfileStore(Path(tmp))
            app = KillshotApp(store)
            async with app.run_test(size=(80, 24)) as pilot:
                await pilot.pause()
                button_ids = {button.id for button in app.query("Button")}
                self.assertTrue({
                    "add-user", "add-target", "delete-target", "health-button", "variables-button",
                    "deploy-button", "modules-button", "sessions-button", "clear-button", "doctor-button", "exit-button",
                }.issubset(button_ids))
                self.assertEqual(app.query_one("#profiles").row_count, 0)

                await pilot.click("#add-user")
                await pilot.pause()
                self.assertIsInstance(app.screen, CredentialModal)
                app.screen.query_one("#credential-name", Input).value = "lab-user"
                app.screen.query_one("#credential-username", Input).value = "operator"
                app.screen.query_one("#credential-password", Input).value = "temporary"
                await pilot.pause()
                await pilot.click("#save-user")
                await pilot.pause()

                await pilot.click("#add-target")
                await pilot.pause()
                self.assertIsInstance(app.screen, TargetModal)
                app.screen.query_one("#target-credential", Select).value = "lab-user"
                await pilot.click("#add-deploy")
                await pilot.pause()
                self.assertIsInstance(app.screen, TargetModal)
                self.assertIn("Required", str(app.screen.query_one("#target-error").render()))
                values = {
                    "target-name": "bench", "target-host": "192.0.2.10",
                    "target-port": "22",
                    "target-listener": "443", "target-callback": "192.0.2.20",
                    "target-runner": "/tmp/runner.exe",
                }
                for selector, value in values.items():
                    app.screen.query_one(f"#{selector}", Input).value = value
                await pilot.pause()
                await pilot.click("#save-target")
                await pilot.pause()
                self.assertEqual(store.load_all()["bench"].host, "192.0.2.10")

                await pilot.click("#modules-button")
                await pilot.pause()
                self.assertIsInstance(app.screen, ModuleModal)
                await pilot.click("#cancel")
                await pilot.pause()

                await pilot.click("#exit-button")
                await pilot.pause()

    async def test_wide_terminal_mounts(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = KillshotApp(ProfileStore(Path(tmp)))
            async with app.run_test(size=(120, 40)) as pilot:
                await pilot.pause()
                self.assertEqual(app.query_one("#profiles").row_count, 0)
                await pilot.press("ctrl+q")
