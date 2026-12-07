#!/usr/bin/env python3
"""Run read-only modules that existing GOAD roles already satisfy."""
from pathlib import Path
import json, subprocess
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/goad/tier1'; OUT.mkdir(parents=True,exist_ok=True)
DC=('dc01','ldap','192.168.56.10','sevenkingdoms.local','/tmp/.goad-dc01-pass')
SMB=('srv02','smb','192.168.56.22','north.sevenkingdoms.local','/tmp/.goad-north-pass')
jobs=[
 (DC,'adcs',[]),(DC,'certipy-find',['ENABLED=true']),(DC,'dns-nonsecure',[]),
 (DC,'entra-id',[]),(DC,'get-network',['ONLY_HOSTS=true']),(DC,'maq',[]),
 (DC,'obsolete',[]),(DC,'subnets',['SHOWSERVERS=true']),(DC,'user-desc',[]),
 (SMB,'gpp_privileges',[]),(SMB,'ioxidresolver',[]),(SMB,'ntlmv1',[]),
 (SMB,'presence',[]),(SMB,'spooler',[]),(SMB,'install_elevated',[]),
 (SMB,'lockscreendoors',[]),(SMB,'uac',[]),(SMB,'get_netconnections',[]),
 (SMB,'test_connection',['HOST=192.168.56.10']),(SMB,'bitlocker',[]),
]
results=[]
for host,m,opts in jobs:
 label,proto,address,domain,pfile=host; pw=Path(pfile).read_text().strip()
 argv=['nxc',proto,address,'-u','administrator','-d',domain,'-p',pfile,'-M',m,'--no-progress']+(['-o',*opts] if opts else [])
 try:
  cp=subprocess.run(argv,capture_output=True,text=True,timeout=180); text=(cp.stdout+cp.stderr).replace(pw,'********'); rc=cp.returncode
  state='pass' if rc==0 and 'Traceback' not in text and 'Unexpected error' not in text and 'Could not retrieve output file' not in text else 'fail'
 except subprocess.TimeoutExpired as exc:
  a=exc.stdout or b''; b=exc.stderr or b''; a=a.decode(errors='replace') if isinstance(a,bytes) else a; b=b.decode(errors='replace') if isinstance(b,bytes) else b
  text=(a+b).replace(pw,'********')+'\nTIMEOUT\n'; rc=124; state='timeout'
 log=OUT/f'{label}-{m}.log'; log.write_text(text); log.chmod(0o600)
 results.append({'host':label,'module':m,'state':state,'returncode':rc,'log':str(log)})
summary={'counts':{s:sum(x['state']==s for x in results) for s in ('pass','fail','timeout')},'results':results}
(OUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n'); print(json.dumps(summary['counts']))
