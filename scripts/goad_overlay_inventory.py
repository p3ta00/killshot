#!/usr/bin/env python3
from pathlib import Path
import json, os, subprocess
ROOT=Path(__file__).resolve().parents[1]
HOSTS=[('dc01','192.168.56.10','sevenkingdoms.local','/tmp/.goad-dc01-pass'),('dc02','192.168.56.11','north.sevenkingdoms.local','/tmp/.goad-north-pass'),('dc03','192.168.56.12','essos.local','/tmp/.goad-essos-pass'),('srv02','192.168.56.22','north.sevenkingdoms.local','/tmp/.goad-north-pass'),('srv03','192.168.56.23','essos.local','/tmp/.goad-essos-pass')]
PS=r"& 'C:\Windows\Temp\killshot-overlay-inventory.ps1'"
out=ROOT/'results/goad/overlay-inventory'; out.mkdir(parents=True,exist_ok=True); summary=[]
for label,address,domain,pfile in HOSTS:
 pw=Path(pfile).read_text().strip()
 upload=['nxc','smb',address,'-u','administrator','-d',domain,'-p',pfile,'--put-file',str(ROOT/'fixtures/goad-overlay-inventory.ps1'),r'\Windows\Temp\killshot-overlay-inventory.ps1','--no-progress']
 subprocess.run(upload,cwd=ROOT,capture_output=True,text=True,timeout=120)
 argv=['python','killshot_cli.py','smb',address,'-u','administrator','-d',domain,'-p',pw,'-X',PS,'--execution-timeout','240']
 cp=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,timeout=300,env={**os.environ,'XDG_STATE_HOME':'/tmp/killshot-state'})
 text=((cp.stdout or '')+(cp.stderr or '')).replace(pw,'********'); log=out/f'{label}.log'; log.write_text(text); log.chmod(0o600)
 lines=[x.strip() for x in text.splitlines() if x.strip().startswith('{') and x.strip().endswith('}')]
 data=None
 for line in lines:
  try: data=json.loads(line)
  except json.JSONDecodeError: pass
 summary.append({'host':label,'address':address,'returncode':cp.returncode,'inventory':data,'log':str(log)})
 subprocess.run(['nxc','smb',address,'-u','administrator','-d',domain,'-p',pfile,'--no-output','-x',r'del /f /q C:\Windows\Temp\killshot-overlay-inventory.ps1','--no-progress'],capture_output=True,text=True,timeout=120)
path=ROOT/'results/goad/overlay-inventory.json'; path.write_text(json.dumps(summary,indent=2)+'\n'); path.chmod(0o600)
print(json.dumps([{'host':x['host'],'returncode':x['returncode'],'parsed':x['inventory'] is not None} for x in summary]))
