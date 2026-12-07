#!/usr/bin/env python3
"""Exercise Killshot's runner-backed command path on every GOAD host."""
from __future__ import annotations
import json
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
HOSTS = [
    ("dc01", "192.168.56.10", "sevenkingdoms.local", "/tmp/.goad-dc01-pass"),
    ("dc02", "192.168.56.11", "north.sevenkingdoms.local", "/tmp/.goad-north-pass"),
    ("dc03", "192.168.56.12", "essos.local", "/tmp/.goad-essos-pass"),
    ("srv02", "192.168.56.22", "north.sevenkingdoms.local", "/tmp/.goad-north-pass"),
    ("srv03", "192.168.56.23", "essos.local", "/tmp/.goad-essos-pass"),
]
OUT = ROOT / "results/goad/runner"
OUT.mkdir(parents=True, exist_ok=True)
results=[]
for label, address, domain, password_file in HOSTS:
  for mode, command, marker in (
      ("cmd", r"whoami & dir C:\Windows\Temp", "Directory of"),
      ("powershell", r"Write-Output KILLSHOT_PS_OK; Get-ChildItem C:\Windows\Temp", "KILLSHOT_PS_OK"),
  ):
    password=Path(password_file).read_text().strip()
    flag = "-X" if mode == "powershell" else "-x"
    argv=["python", "killshot_cli.py", "smb", address, "-u", "administrator", "-d", domain,
          "-p", password, flag, command, "--execution-timeout", "180"]
    started=time.time()
    try:
        p=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,timeout=240,
                         env={**__import__('os').environ,"XDG_STATE_HOME":"/tmp/killshot-state"})
        text=(p.stdout or '')+(p.stderr or '')
        password=Path(password_file).read_text().strip()
        text=text.replace(password,"********")
        state="pass" if p.returncode==0 and marker in text else "fail"
        rc=p.returncode
    except subprocess.TimeoutExpired as exc:
        text=((exc.stdout or b'').decode(errors='replace') if isinstance(exc.stdout,bytes) else (exc.stdout or ''))
        text+="\nKILLSHOT_RUNNER_TIMEOUT=240\n"; state="timeout"; rc=124
    log=OUT/f"{label}-{mode}.log"; log.write_text(text); log.chmod(0o600)
    results.append({"host":label,"address":address,"mode":mode,"state":state,"returncode":rc,"seconds":round(time.time()-started,2),"log":str(log)})
summary={"counts":{s:sum(x['state']==s for x in results) for s in ('pass','fail','timeout')},"results":results}
path=ROOT/"results/goad/runner-summary.json"; path.write_text(json.dumps(summary,indent=2)+"\n"); path.chmod(0o600)
print(json.dumps(summary['counts']))
raise SystemExit(1 if summary['counts']['fail'] or summary['counts']['timeout'] else 0)
