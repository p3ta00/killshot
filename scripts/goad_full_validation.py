#!/usr/bin/env python3
"""Run the GOAD-safe NXC validation plan with redacted per-run evidence."""
from __future__ import annotations

import concurrent.futures
import json
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "results/goad/validation-plan.json"
OUT = ROOT / "results/goad/live"
OUT.mkdir(parents=True, exist_ok=True)

HOSTS = [
    ("dc01", "192.168.56.10", "sevenkingdoms.local", Path("/tmp/.goad-dc01-pass"), {"smb", "ldap", "winrm"}),
    ("dc02", "192.168.56.11", "north.sevenkingdoms.local", Path("/tmp/.goad-north-pass"), {"smb", "ldap", "winrm"}),
    ("dc03", "192.168.56.12", "essos.local", Path("/tmp/.goad-essos-pass"), {"smb", "ldap", "winrm"}),
    ("srv02", "192.168.56.22", "north.sevenkingdoms.local", Path("/tmp/.goad-north-pass"), {"smb", "winrm"}),
    ("srv03", "192.168.56.23", "essos.local", Path("/tmp/.goad-essos-pass"), {"smb", "winrm"}),
]


def run_one(job: tuple[str, str, str, Path, str, str]) -> dict[str, object]:
    label, host, domain, password_file, protocol, module = job
    password = password_file.read_text(encoding="utf-8").strip()
    argv = [
        "nxc", protocol, host, "-u", "administrator", "-d", domain,
        "-p", str(password_file), "-M", module, "--no-progress",
    ]
    started = time.time()
    try:
        completed = subprocess.run(argv, capture_output=True, text=True, timeout=120)
        output = (completed.stdout or "") + (completed.stderr or "")
        state = "pass" if completed.returncode == 0 and "[-]" not in output else "fail"
        returncode = completed.returncode
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout or b""
        stderr = exc.stderr or b""
        if isinstance(stdout, bytes):
            stdout = stdout.decode(errors="replace")
        if isinstance(stderr, bytes):
            stderr = stderr.decode(errors="replace")
        output = stdout + stderr + "\nKILLSHOT_VALIDATION_TIMEOUT=120\n"
        state, returncode = "timeout", 124
    output = output.replace(password, "********")
    path = OUT / f"{label}-{protocol}-{module}.log"
    path.write_text(output, encoding="utf-8")
    path.chmod(0o600)
    return {
        "host": label, "address": host, "domain": domain, "protocol": protocol,
        "module": module, "state": state, "returncode": returncode,
        "seconds": round(time.time() - started, 2), "log": str(path),
    }


def main() -> int:
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    jobs = []
    for record in plan["records"]:
        if not record["live_eligible"]:
            continue
        supported = set(record["protocols"])
        for label, host, domain, password_file, services in HOSTS:
            available = supported & services
            if not available:
                continue
            protocol = "ldap" if "ldap" in available else "smb" if "smb" in available else sorted(available)[0]
            jobs.append((label, host, domain, password_file, protocol, record["module"]))
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(run_one, jobs))
    summary = {
        "schema_version": 1,
        "jobs": len(results),
        "counts": {state: sum(item["state"] == state for item in results) for state in ("pass", "fail", "timeout")},
        "results": sorted(results, key=lambda item: (item["module"], item["host"])),
    }
    path = ROOT / "results/goad/live-summary.json"
    path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    path.chmod(0o600)
    print(json.dumps({"jobs": summary["jobs"], "counts": summary["counts"], "summary": str(path)}))
    return 1 if summary["counts"]["fail"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
