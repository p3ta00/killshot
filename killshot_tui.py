#!/usr/bin/env python3
"""Tokyo Night Textual interface for Killshot Ops."""

from __future__ import annotations

import json
from pathlib import Path

from textual import work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, DataTable, Footer, Header, Input, Label, RichLog, Select, Static

from killshot_modules import MODULES
from killshot_ops import CredentialProfile, CredentialStore, OpsError, ProfileStore, SliverOrchestrator


TOKYO_NIGHT = """
Screen { background: #1a1b26; color: #c0caf5; }
Header, Footer { background: #16161e; color: #7aa2f7; }
#title { height: 3; content-align: center middle; color: #bb9af7; text-style: bold; }
#body { height: 1fr; padding: 0 1; }
#sidebar { width: 31; border: round #3d59a1; background: #16161e; padding: 1; }
#workspace { width: 1fr; margin-left: 1; }
.card { border: round #3d59a1; background: #16161e; padding: 1; margin-bottom: 1; }
#health { height: 9; }
#profiles { height: 4; margin-bottom: 1; }
#nav { height: 8; layout: grid; grid-size: 2 6; grid-columns: 1fr 1fr; grid-rows: 1 1 1 1 1 1; grid-gutter: 0 1; }
#nav Button { width: 1fr; min-width: 8; height: 1; border: none; padding: 0 1; }
#console { height: 1fr; border: round #7aa2f7; background: #101014; padding: 0 1; }
#command { dock: bottom; border: tall #7dcfff; background: #16161e; color: #c0caf5; }
DataTable { height: 1fr; background: #16161e; }
DataTable > .datatable--header { background: #24283b; color: #7dcfff; text-style: bold; }
Button { background: #24283b; color: #c0caf5; border: tall #3d59a1; }
Button:hover { background: #3d59a1; border: tall #7aa2f7; }
Button.-primary { background: #7aa2f7; color: #16161e; }
.modal { width: 72; height: auto; max-height: 85%; border: round #bb9af7; background: #1a1b26; padding: 2; }
.target-modal, .credential-modal { height: 90%; }
.form-scroll { height: 1fr; padding-right: 1; }
.field-label { color: #7dcfff; text-style: bold; margin-top: 1; }
#target-error { color: #f7768e; min-height: 1; margin-bottom: 1; }
.modal Input, .modal Select { margin-bottom: 1; }
.modal-buttons { height: 3; align: right middle; }
.muted { color: #565f89; }
"""


class RuntimeModal(ModalScreen[dict[str, str] | None]):
    def __init__(self, values: dict[str, str]):
        super().__init__()
        self.values = values

    def compose(self) -> ComposeResult:
        with Container(classes="modal"):
            yield Label("Runtime Variables")
            yield Label("Secrets remain in memory and are cleared when Killshot exits.", classes="muted")
            yield Input(value=self.values.get("session", ""), placeholder="Sliver session ID or name", id="session")
            yield Input(value=self.values.get("runner", ""), placeholder="Transparent runner path", id="runner")
            yield Input(value=self.values.get("password", ""), placeholder="SSH password (optional)", password=True, id="password")
            with Horizontal(classes="modal-buttons"):
                yield Button("Cancel", id="cancel")
                yield Button("Save in memory", id="save", variant="primary")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.dismiss(None)
        else:
            self.dismiss({name: self.query_one(f"#{name}", Input).value for name in ("session", "runner", "password")})


class CredentialModal(ModalScreen[dict[str, str] | None]):
    def compose(self) -> ComposeResult:
        with Container(classes="modal credential-modal"):
            yield Label("Add Reusable User")
            yield Label("Passwords are encrypted in the local Killshot vault. NTLM hashes are not accepted.", classes="muted")
            yield Static("", id="credential-error")
            with VerticalScroll(classes="form-scroll"):
                yield Label("Credential name", classes="field-label")
                yield Input(placeholder="windows-admin", id="credential-name")
                yield Label("Username", classes="field-label")
                yield Input(placeholder="root", id="credential-username")
                yield Label("Authentication", classes="field-label")
                yield Select((("Password", "password"), ("SSH key", "key")), value="password", id="credential-auth")
                yield Label("Password", classes="field-label")
                yield Input(placeholder="Encrypted at rest", password=True, id="credential-password")
                yield Label("SSH identity path", classes="field-label")
                yield Input(placeholder="/home/kali/.ssh/killshot_lab", id="credential-identity")
            with Horizontal(classes="modal-buttons"):
                yield Button("Cancel", id="cancel")
                yield Button("Save User", id="save-user", variant="primary")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.dismiss(None)
            return
        result = {
            "name": self.query_one("#credential-name", Input).value.strip(),
            "username": self.query_one("#credential-username", Input).value.strip(),
            "auth": str(self.query_one("#credential-auth", Select).value),
            "password": self.query_one("#credential-password", Input).value,
            "identity": self.query_one("#credential-identity", Input).value.strip(),
        }
        try:
            profile = CredentialProfile(name=result["name"], username=result["username"],
                                        auth=result["auth"], identity=result["identity"])
            profile.validate()
            if profile.auth == "password" and not result["password"]:
                raise OpsError("password is required")
        except OpsError as exc:
            self.query_one("#credential-error", Static).update(f"[bold #f7768e]{exc}[/]")
            return
        self.dismiss(result)


class TargetModal(ModalScreen[dict[str, str] | None]):
    def __init__(self, credential_names: list[str]):
        super().__init__()
        self.credential_names = credential_names

    def compose(self) -> ComposeResult:
        with Container(classes="modal target-modal"):
            yield Label("Add Authorized Target")
            yield Label("Create a delivery profile. Nothing is executed until you select Deploy.", classes="muted")
            yield Static("", id="target-error")
            with VerticalScroll(classes="form-scroll"):
                yield Label("Profile name", classes="field-label")
                yield Input(placeholder="windows-lab", id="target-name")
                yield Label("Target host or IP", classes="field-label")
                yield Input(placeholder="192.168.1.144", id="target-host")
                yield Label("Reusable user", classes="field-label")
                yield Select(((name, name) for name in self.credential_names), prompt="Select a stored user", id="target-credential")
                yield Label("SSH port", classes="field-label")
                yield Input(value="22", id="target-port", type="integer")
                yield Label("Transparent runner path on Kali", classes="field-label")
                yield Input(value="/home/kali/dev/avbypass/runner.exe", id="target-runner")
                yield Label("Sliver listener port", classes="field-label")
                yield Input(value="443", id="target-listener", type="integer")
                yield Label("Callback address reachable from the target", classes="field-label")
                yield Input(placeholder="127.0.0.1 (current reverse-tunnel setup)", id="target-callback")
            with Horizontal(classes="modal-buttons"):
                yield Button("Cancel", id="cancel")
                yield Button("Save Only", id="save-target")
                yield Button("Add & Deploy", id="add-deploy", variant="primary")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.dismiss(None)
            return
        fields = ("target-name", "target-host", "target-port", "target-runner",
                  "target-listener", "target-callback")
        result = {field.removeprefix("target-"): self.query_one(f"#{field}", Input).value.strip() for field in fields}
        credential = self.query_one("#target-credential", Select).value
        result["credential"] = "" if credential is Select.BLANK else str(credential)
        try:
            required = {"name": "profile name", "host": "target host", "credential": "stored user",
                        "port": "SSH port", "listener": "listener port", "callback": "callback address"}
            missing = [label for key, label in required.items() if not result[key]]
            if missing:
                raise ValueError("Required: " + ", ".join(missing))
            if event.button.id == "add-deploy" and not result["runner"]:
                raise ValueError("runner path is required for Add & Deploy")
            for key, label in (("port", "SSH port"), ("listener", "listener port")):
                value = int(result[key])
                if not 1 <= value <= 65535:
                    raise ValueError(f"{label} must be between 1 and 65535")
        except ValueError as exc:
            self.query_one("#target-error", Static).update(f"[bold]Check the form:[/] {exc}")
            return
        result["deploy"] = "true" if event.button.id == "add-deploy" else "false"
        self.dismiss(result)


class ModuleModal(ModalScreen[tuple[str, str] | None]):
    def compose(self) -> ComposeResult:
        options = []
        for module in MODULES:
            for action in module.actions:
                state = "ready" if action.executable else "blocked"
                options.append((f"{module.label} / {action.label} [{state}]", f"{module.name}:{action.name}"))
        with Container(classes="modal"):
            yield Label("Module Launcher")
            yield Label("Read-only actions execute through the active Sliver session.", classes="muted")
            yield Select(options, prompt="Choose a module action", id="module-action")
            with Horizontal(classes="modal-buttons"):
                yield Button("Cancel", id="cancel")
                yield Button("Run", id="run", variant="primary")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.dismiss(None)
            return
        value = self.query_one("#module-action", Select).value
        if value is Select.BLANK:
            return
        module, action = str(value).split(":", 1)
        self.dismiss((module, action))


class KillshotApp(App):
    CSS = TOKYO_NIGHT
    TITLE = "KILLSHOT // LAB OPERATIONS"
    SUB_TITLE = "Sliver orchestration • authorized targets only"
    BINDINGS = [Binding("q", "quit", "Quit", priority=True), Binding("ctrl+q", "quit", "Quit", priority=True),
                Binding("ctrl+c", "quit", "Quit", priority=True), ("r", "refresh", "Refresh"),
                ("v", "runtime", "Variables"), ("m", "modules", "Modules"),
                ("ctrl+l", "clear_console", "Clear console")]

    def __init__(self, store: ProfileStore):
        super().__init__()
        self.store = store
        self.credential_store = CredentialStore(store.config_dir)
        self.profiles = store.load_all()
        self.active_name = next(iter(self.profiles), "")
        self.runtime: dict[str, dict[str, str]] = {}

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield Static("K I L L S H O T   //   O P E R A T O R   C O N S O L E", id="title")
        with Horizontal(id="body"):
            with Vertical(id="sidebar"):
                yield Label("ENGAGEMENT TARGET", classes="field-label")
                yield DataTable(id="profiles", cursor_type="row")
                with Container(id="nav"):
                    yield Button("＋ Add User", id="add-user", variant="primary")
                    yield Button("＋ Add Target", id="add-target", variant="primary")
                    yield Button("Health", id="health-button")
                    yield Button("Runtime", id="variables-button")
                    yield Button("Gen + Deploy", id="deploy-button", variant="primary")
                    yield Button("Sessions", id="sessions-button")
                    yield Button("Modules", id="modules-button")
                    yield Button("Self Test", id="doctor-button")
                    yield Button("Clear Log", id="clear-button")
                    yield Button("− Delete", id="delete-target")
                    yield Button("Exit Killshot", id="exit-button")
            with Vertical(id="workspace"):
                yield Static("Select a target profile", id="health", classes="card")
                yield RichLog(id="console", wrap=True, highlight=True, markup=True)
                yield Input(placeholder="Sliver: sessions, use <id>, ping, whoami, pwd, ls, ps, jobs, sa-*", id="command")
        yield Footer()

    def on_mount(self) -> None:
        self._reload_profiles()
        self._write("[bold #bb9af7]Killshot Ops ready[/]")
        self._write("[#565f89]No tmux. Add an authorized target to begin. Press q, Ctrl+Q, or Ctrl+C to exit.[/]")

    def _reload_profiles(self) -> None:
        self.profiles = self.store.load_all()
        table = self.query_one("#profiles", DataTable)
        table.clear(columns=True)
        table.add_columns("Profile", "Target")
        for profile in self.profiles.values():
            user = profile.credential or profile.username
            table.add_row(profile.name, f"{user} → {profile.host}", key=profile.name)
        self.active_name = next(iter(self.profiles), "")
        if self.active_name and table.row_count:
            table.move_cursor(row=0)
            self.query_one("#health", Static).update(f"[bold #7dcfff]{self.active_name}[/]\nPress Health to validate target, controller and listener.")
        else:
            self.query_one("#health", Static).update(
                "[bold #e0af68]NO ACTIVE ENGAGEMENT[/]\n\n"
                "Click [bold #7aa2f7]＋ Add User[/], then [bold #7aa2f7]＋ Add Target[/].\n"
                "Choose [bold]Add & Deploy[/] and Killshot will start Sliver, create the listener, "
                "generate and deliver the payload, then select the arriving session."
            )
        enabled = bool(self.active_name)
        for button_id in ("health-button", "variables-button", "deploy-button", "sessions-button",
                          "modules-button", "delete-target"):
            self.query_one(f"#{button_id}", Button).disabled = not enabled
        self.query_one("#add-target", Button).disabled = not bool(self.credential_store.load_all())

    def _active(self):
        if not self.active_name or self.active_name not in self.profiles:
            raise OpsError("select an authorized profile first")
        return self.profiles[self.active_name]

    def _ops(self) -> SliverOrchestrator:
        profile = self._active()
        return SliverOrchestrator(profile, password=self.runtime.get(profile.name, {}).get("password") or None)

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        self.active_name = str(event.row_key.value)
        self.query_one("#health", Static).update(f"[bold #7dcfff]{self.active_name}[/]\nPress Health to validate target, controller and listener.")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        actions = {"health-button": self.action_refresh, "variables-button": self.action_runtime,
                   "deploy-button": self.deploy, "modules-button": self.action_modules,
                   "sessions-button": lambda: self.console_command("sessions"),
                   "clear-button": self.action_clear_console, "add-target": self.add_target,
                   "add-user": self.add_user, "doctor-button": self.run_doctor,
                   "delete-target": self.delete_target, "exit-button": self.exit}
        handler = actions.get(event.button.id or "")
        if handler:
            handler()

    def add_target(self) -> None:
        names = list(self.credential_store.load_all())
        if not names:
            self._error("add a reusable user before adding a target")
            return
        self.push_screen(TargetModal(names), self._target_added)

    def add_user(self) -> None:
        self.push_screen(CredentialModal(), self._user_added)

    def _user_added(self, result: dict[str, str] | None) -> None:
        if result is None:
            return
        try:
            profile = CredentialProfile(name=result["name"], username=result["username"],
                                        auth=result["auth"], identity=result["identity"])
            self.credential_store.save(profile, result["password"])
            self._reload_profiles()
            self._write(f"[#9ece6a]Stored reusable user {profile.name} in the encrypted vault.[/]")
        except OpsError as exc:
            self._error(str(exc))

    def _target_added(self, result: dict[str, str] | None) -> None:
        if result is None:
            return
        try:
            from killshot_ops import TargetProfile
            credential, _ = self.credential_store.resolve(result["credential"])
            profile = TargetProfile(
                name=result["name"], host=result["host"], username=credential.username,
                credential=credential.name, ssh_port=int(result["port"]),
                auth="key" if credential.auth == "key" else "prompt", identity=credential.identity,
                listener_port=int(result["listener"]), callback=result["callback"], authorized=True,
            )
            self.store.save(profile)
            self._reload_profiles()
            self.active_name = profile.name
            self.runtime[profile.name] = {
                "password": "",
                "runner": result.get("runner", ""),
                "session": "",
            }
            self._write(f"[#9ece6a]Added authorized target {profile.name}.[/]")
            if result.get("deploy") == "true":
                self._write("[#e0af68]Starting Sliver, listener, payload generation and delivery…[/]")
                self.deploy_worker()
        except (OpsError, ValueError) as exc:
            self._error(str(exc))

    def run_doctor(self) -> None:
        self.doctor_worker()

    @work(thread=True, exclusive=True, group="doctor")
    def doctor_worker(self) -> None:
        import subprocess
        import sys
        script = Path(__file__).with_name("killshot_doctor.py")
        result = subprocess.run([sys.executable, str(script), "--json"], capture_output=True, text=True, timeout=60)
        message = result.stdout if result.stdout else result.stderr
        self.call_from_thread(self._write, message)

    def delete_target(self) -> None:
        if not self.active_name:
            self._error("no target selected")
            return
        name = self.active_name
        if self.store.delete(name):
            self.runtime.pop(name, None)
            self._reload_profiles()
            self._write(f"[#e0af68]Deleted target profile {name}.[/]")

    def action_refresh(self) -> None:
        self.health_worker()

    @work(thread=True, exclusive=True, group="health")
    def health_worker(self) -> None:
        try:
            status = self._ops().status()
            lines = [f"[bold #7dcfff]{self.active_name}[/]"] + [
                f"{'[green]●[/]' if value else '[red]●[/]'} {key.replace('_', ' ')}"
                for key, value in status.items() if isinstance(value, bool)]
            self.call_from_thread(self.query_one("#health", Static).update, "\n".join(lines))
        except Exception as exc:
            self.call_from_thread(self._error, str(exc))

    def action_runtime(self) -> None:
        if self.active_name:
            self.push_screen(RuntimeModal(self.runtime.get(self.active_name, {})), self._runtime_saved)

    def _runtime_saved(self, result: dict[str, str] | None) -> None:
        if result is not None:
            self.runtime[self.active_name] = result
            self._write("[#9ece6a]Runtime variables updated in memory.[/]")

    def action_modules(self) -> None:
        self.push_screen(ModuleModal(), self._module_selected)

    def _module_selected(self, result: tuple[str, str] | None) -> None:
        if result:
            self.module_worker(*result)

    @work(thread=True, exclusive=True, group="module")
    def module_worker(self, module_name: str, action_name: str) -> None:
        try:
            module = next(item for item in MODULES if item.name == module_name)
            action = next(item for item in module.actions if item.name == action_name)
            if not action.executable:
                raise OpsError(action.reason)
            session = self.runtime.get(self.active_name, {}).get("session", "")
            result = self._ops().run_read_only(session, action.command)
            self.call_from_thread(self._write, result["output"])
        except Exception as exc:
            self.call_from_thread(self._error, str(exc))

    def deploy(self) -> None:
        self.deploy_worker()

    @work(thread=True, exclusive=True, group="deploy")
    def deploy_worker(self) -> None:
        try:
            values = self.runtime.get(self.active_name, {})
            runner = values.get("runner")
            if not runner:
                raise OpsError("set the transparent runner path under Variables first")
            self.call_from_thread(self._write, "[#e0af68]Starting verified deployment…[/]")
            result = self._ops().deploy(Path(runner))
            values["session"] = str(result["session_name"])
            self.call_from_thread(self._write, json.dumps(result, indent=2))
        except Exception as exc:
            self.call_from_thread(self._error, str(exc))

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "command" and event.value.strip():
            command = event.value.strip()
            event.input.clear()
            self.console_command(command)

    def console_command(self, command: str) -> None:
        self.console_worker(command)

    @work(thread=True, exclusive=True, group="console")
    def console_worker(self, command: str) -> None:
        try:
            output = self._ops().run_console_command(command)
            self.call_from_thread(self._write, f"[bold #7aa2f7]> {command}[/]\n{output}")
        except Exception as exc:
            self.call_from_thread(self._error, str(exc))

    def action_clear_console(self) -> None:
        self.query_one("#console", RichLog).clear()

    def _write(self, message: str) -> None:
        self.query_one("#console", RichLog).write(message)

    def _error(self, message: str) -> None:
        self._write(f"[bold #f7768e]ERROR[/] {message}")

    def on_unmount(self) -> None:
        self.runtime.clear()


def run_tui(store: ProfileStore | None = None) -> None:
    KillshotApp(store or ProfileStore()).run()


if __name__ == "__main__":
    run_tui()
