#!/usr/bin/env python3
"""Create/remove the reversible CASTELBLACK -> BRAAVOS SQL link fixture."""
from pathlib import Path
import argparse, secrets, string, subprocess

HOSTS={
 'local':('192.168.56.22','north.sevenkingdoms.local',Path('/tmp/.goad-north-pass')),
 'remote':('192.168.56.23','essos.local',Path('/tmp/.goad-essos-pass')),
}

def query(side, sql, redactions=()):
    host,domain,pfile=HOSTS[side]
    password=pfile.read_text().strip()
    cp=subprocess.run(['nxc','mssql',host,'-u','administrator','-d',domain,'-p',str(pfile),'-q',sql,'--no-progress'],capture_output=True,text=True,timeout=120)
    text=(cp.stdout+cp.stderr).replace(password,'********')
    for value in redactions: text=text.replace(value,'********')
    if cp.returncode or '[-]' in text or 'ERROR(' in text:
        raise RuntimeError(text.strip())
    return text

def install():
    password='Ks!'+''.join(secrets.choice(string.ascii_letters+string.digits) for _ in range(24))
    query('remote',f"IF EXISTS(SELECT 1 FROM sys.server_principals WHERE name=N'killshot_link') DROP LOGIN [killshot_link]; CREATE LOGIN [killshot_link] WITH PASSWORD=N'{password}', CHECK_POLICY=OFF; ALTER SERVER ROLE [sysadmin] ADD MEMBER [killshot_link];",(password,))
    query('local',f"IF EXISTS(SELECT 1 FROM sys.linked_logins ll JOIN sys.servers s ON ll.server_id=s.server_id JOIN sys.server_principals p ON ll.local_principal_id=p.principal_id WHERE s.name=N'BRAAVOS' AND p.name=N'NORTH\\Administrator') EXEC master.dbo.sp_droplinkedsrvlogin @rmtsrvname=N'BRAAVOS', @locallogin=N'NORTH\\Administrator'; EXEC master.dbo.sp_addlinkedsrvlogin @rmtsrvname=N'BRAAVOS', @useself=N'False', @locallogin=N'NORTH\\Administrator', @rmtuser=N'killshot_link', @rmtpassword=N'{password}';",(password,))
    print('installed CASTELBLACK -> BRAAVOS linked-login fixture')

def remove():
    query('local',"IF EXISTS(SELECT 1 FROM sys.linked_logins ll JOIN sys.servers s ON ll.server_id=s.server_id JOIN sys.server_principals p ON ll.local_principal_id=p.principal_id WHERE s.name=N'BRAAVOS' AND p.name=N'NORTH\\Administrator') EXEC master.dbo.sp_droplinkedsrvlogin @rmtsrvname=N'BRAAVOS', @locallogin=N'NORTH\\Administrator';")
    query('remote',"IF EXISTS(SELECT 1 FROM sys.server_principals WHERE name=N'killshot_link') DROP LOGIN [killshot_link];")
    print('removed CASTELBLACK -> BRAAVOS linked-login fixture')

p=argparse.ArgumentParser(); p.add_argument('action',choices=('install','remove')); args=p.parse_args()
install() if args.action=='install' else remove()
