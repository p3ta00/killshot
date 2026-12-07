#!/usr/bin/env python3
"""Self-test and configuration audit for Killshot Ops."""

from __future__ import annotations

import argparse
import importlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

from killshot_ops import CredentialStore, ProfileStore


def check(name: str, function) -> dict[str, object]:
    try:
        detail = function()
        return {"name": name, "ok": True, "detail": str(detail or "ok")}
    except Exception as exc:
        return {"name": name, "ok": False, "detail": str(exc)}


def require_module(name: str) -> str:
    module = importlib.import_module(name)
    return getattr(module, "__version__", "installed")


def require_file(path: Path, executable: bool = False) -> str:
    if not path.is_file():
        raise RuntimeError(f"missing: {path}")
    if executable and not os.access(path, os.X_OK):
        raise RuntimeError(f"not executable: {path}")
    return str(path)


def secure_mode(path: Path) -> str:
    if not path.exists():
        return "not created yet"
    mode = stat.S_IMODE(path.stat().st_mode)
    if mode & 0o077:
        raise RuntimeError(f"insecure mode {mode:o}: {path}")
    return f"{mode:o} {path}"


def validate_references() -> str:
    profiles = ProfileStore().load_all()
    credentials = CredentialStore().load_all()
    missing = [f"{name}->{profile.credential}" for name, profile in profiles.items()
               if profile.credential and profile.credential not in credentials]
    if missing:
        raise RuntimeError("missing credential references: " + ", ".join(missing))
    return f"{len(profiles)} targets, {len(credentials)} users"


def console_bench() -> str:
    root = Path(__file__).resolve().parent
    result = subprocess.run([sys.executable, "-m", "unittest", "tests.test_cli"], cwd=root,
                            capture_output=True, text=True, timeout=45)
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout).strip())
    return "Killshot auth, help, generation, and delivery workflows passed"


def run_checks() -> list[dict[str, object]]:
    root = Path(__file__).resolve().parent
    config = Path.home() / ".config/killshot"
    return [
        check("Textual", lambda: require_module("textual")),
        check("Pexpect", lambda: require_module("pexpect")),
        check("Cryptography", lambda: require_module("cryptography")),
        check("Killshot launcher", lambda: require_file(Path.home() / ".local/bin/killshot", True)),
        check("Transparent runner", lambda: require_file(root / "runner.exe")),
        check("Sliver server", lambda: require_file(Path.home() / ".local/bin/sliver-server-master", True)),
        check("Profile permissions", lambda: secure_mode(config / "profiles.json")),
        check("Credential permissions", lambda: secure_mode(config / "credentials.json")),
        check("Vault key permissions", lambda: secure_mode(config / "vault.key")),
        check("Stored references", validate_references),
        check("CLI workflow bench", console_bench),
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Killshot's local installation and CLI workflows")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    checks = run_checks()
    ok = all(item["ok"] for item in checks)
    if args.json:
        print(json.dumps({"ok": ok, "checks": checks}, indent=2))
    else:
        for item in checks:
            print(f"[{'PASS' if item['ok'] else 'FAIL'}] {item['name']}: {item['detail']}")
        print(f"\n{'PASS' if ok else 'FAIL'}: {sum(bool(item['ok']) for item in checks)}/{len(checks)} checks")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
