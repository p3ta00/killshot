#!/usr/bin/env python3
"""Persistent, tmux-free Sliver console controller for Killshot Ops."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import socket
import socketserver
import subprocess
import sys
import threading
import time

import pexpect


PROMPT = r"\[server\] sliver(?: \([^)]*\))? > "
ANSI = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07]*(?:\x07|\x1b\\))")


class ControllerError(RuntimeError):
    pass


def request(socket_path: Path, payload: dict, timeout: int = 30) -> dict:
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(timeout)
        client.connect(str(socket_path))
        client.sendall(json.dumps(payload).encode() + b"\n")
        chunks = bytearray()
        while not chunks.endswith(b"\n"):
            block = client.recv(65536)
            if not block:
                break
            chunks.extend(block)
    response = json.loads(chunks.decode())
    if not response.get("ok"):
        raise ControllerError(response.get("error", "controller request failed"))
    return response


class SliverProcess:
    def __init__(self, binary: str, log_path: Path):
        self.binary = binary
        self.log_path = log_path
        self.lock = threading.Lock()
        self.child: pexpect.spawn | None = None
        self.log = None

    def start(self) -> None:
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self.log = self.log_path.open("a", encoding="utf-8")
        env = dict(os.environ)
        env.update({"NO_COLOR": "1", "TERM": "dumb"})
        self.child = pexpect.spawn(self.binary, encoding="utf-8", codec_errors="replace", timeout=60, env=env)
        self.child.logfile_read = self.log
        self._read_to_prompt(90)

    def alive(self) -> bool:
        return bool(self.child and self.child.isalive())

    def execute(self, command: str, timeout: int = 90) -> str:
        if "\n" in command or "\r" in command:
            raise ControllerError("multiline console commands are not allowed")
        with self.lock:
            if not self.alive():
                raise ControllerError("Sliver server is not running")
            assert self.child is not None
            self._drain_pending()
            self.child.sendline(command)
            return self._read_to_prompt(timeout)

    def _drain_pending(self) -> None:
        """Discard prompt redraws left by terminal cursor-position negotiation."""
        assert self.child is not None
        quiet_since = time.monotonic()
        while time.monotonic() - quiet_since < 0.75:
            try:
                chunk = self.child.read_nonblocking(8192, timeout=0.05)
                quiet_since = time.monotonic()
                if "\x1b[6n" in chunk:
                    self.child.send("\x1b[1;1R")
            except pexpect.TIMEOUT:
                pass
            except pexpect.EOF as exc:
                raise ControllerError("Sliver server exited") from exc

    def _read_to_prompt(self, timeout: int) -> str:
        assert self.child is not None
        deadline = time.monotonic() + timeout
        raw = ""
        while time.monotonic() < deadline:
            try:
                chunk = self.child.read_nonblocking(8192, timeout=0.25)
                raw += chunk
                if "\x1b[6n" in chunk:
                    self.child.send("\x1b[1;1R")
                    self.child.sendline("")
            except pexpect.TIMEOUT:
                pass
            except pexpect.EOF as exc:
                raise ControllerError("Sliver server exited while waiting for its prompt") from exc
            cleaned = ANSI.sub("", raw).replace("\r", "")
            match = re.search(r"\[server\]\s+sliver(?:\s+\([^)]*\))?\s+>\s*$", cleaned)
            if match:
                return cleaned[:match.start()].strip()
            if len(raw) > 4 * 1024 * 1024:
                raw = raw[-2 * 1024 * 1024:]
        raise ControllerError("timed out waiting for the Sliver console prompt")

    def stop(self) -> None:
        with self.lock:
            if self.child and self.child.isalive():
                self.child.terminate(force=True)
            if self.log:
                self.log.close()


class Handler(socketserver.StreamRequestHandler):
    def handle(self) -> None:
        try:
            payload = json.loads(self.rfile.readline().decode())
            action = payload.get("action")
            if action == "status":
                result = {"ok": True, "alive": self.server.sliver.alive(), "pid": self.server.sliver.child.pid}
            elif action == "exec":
                output = self.server.sliver.execute(payload.get("command", ""), int(payload.get("timeout", 90)))
                result = {"ok": True, "output": output}
            elif action == "stop":
                result = {"ok": True}
                threading.Thread(target=self.server.shutdown, daemon=True).start()
            else:
                raise ControllerError(f"unknown action: {action}")
        except Exception as exc:
            result = {"ok": False, "error": str(exc)}
        self.wfile.write(json.dumps(result).encode() + b"\n")


class UnixServer(socketserver.UnixStreamServer):
    def __init__(self, path: str, handler, sliver: SliverProcess):
        self.sliver = sliver
        super().__init__(path, handler)


def serve(socket_path: Path, binary: str, log_path: Path) -> int:
    socket_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        socket_path.unlink()
    except FileNotFoundError:
        pass
    sliver = SliverProcess(binary, log_path)
    sliver.start()
    server = UnixServer(str(socket_path), Handler, sliver)
    os.chmod(socket_path, 0o600)
    try:
        server.serve_forever(poll_interval=0.25)
    finally:
        sliver.stop()
        server.server_close()
        try:
            socket_path.unlink()
        except FileNotFoundError:
            pass
    return 0


def start_background(socket_path: Path, binary: str, log_path: Path, timeout: int = 20) -> dict:
    try:
        return request(socket_path, {"action": "status"}, 2)
    except (OSError, ControllerError, json.JSONDecodeError):
        pass
    python = sys.executable
    daemon_log = log_path.with_name("controller.log")
    stream = daemon_log.open("a", encoding="utf-8")
    subprocess.Popen(
        [python, str(Path(__file__).resolve()), "serve", "--socket", str(socket_path),
         "--binary", binary, "--log", str(log_path)],
        stdin=subprocess.DEVNULL, stdout=stream, stderr=stream, start_new_session=True, close_fds=True,
    )
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            return request(socket_path, {"action": "status"}, 2)
        except (OSError, ControllerError, json.JSONDecodeError):
            time.sleep(0.25)
    raise ControllerError(f"Sliver controller failed to start; see {daemon_log}")


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    cmd = sub.add_parser("serve")
    cmd.add_argument("--socket", required=True, type=Path)
    cmd.add_argument("--binary", required=True)
    cmd.add_argument("--log", required=True, type=Path)
    args = parser.parse_args()
    return serve(args.socket, args.binary, args.log)


if __name__ == "__main__":
    raise SystemExit(main())
