# GOAD module-applicability overlay

Date: 2026-11-21

## Purpose

Make previously inapplicable installed NXC modules testable using real GOAD roles or clearly labeled, reversible `LAB_ONLY` artifacts. All changes preserve Microsoft Defender antivirus, real-time protection, and behavior monitoring. No Kali VM route or VPN state is modified.

## Deployed overlay

### CASTELBLACK file/registry fixture

Installed by `fixtures/goad-overlay.ps1`:

- `KillshotLab` read-only SMB share
- synthetic AWS credentials-shaped file
- benign PowerShell history
- Notepad++ backup artifact
- KeePass discovery filenames/config
- WinSCP portable INI session without a password
- `HKLM\SOFTWARE\KillshotLab\FixtureMarker=LAB_ONLY`

Validated modules:

- `powershell_history`
- `notepad++`
- `winscp`
- `reg-query`

`aws-credentials` and `keepass_discover` reached their correct fixtures but NXC's native WMI executor could not retrieve its transient output file on this host. This is an execution-provider integration gap, not a missing fixture. Killshot's own runner output path succeeds on the same host.

Reset:

```powershell
C:\Windows\Temp\killshot-goad-overlay.ps1 -Action Remove
```

### KINGSLANDING domain fixture

Installed by `fixtures/goad-domain-overlay.ps1`:

- actual unlinked Group Policy Object named `Killshot LAB_ONLY Autologon Fixture`
- synthetic `Registry.xml` containing only unmistakable `LAB_ONLY` values
- disposable pre-created computer `KSLABPC$`, UAC 4128, with the expected lab-only pre-Windows-2000 password semantics

Validated modules:

- `gpp_autologin`
- `pre2k`, including successful discovery and TGT path against the synthetic computer account

Reset:

```powershell
C:\Windows\Temp\killshot-goad-domain-overlay.ps1 -Action Remove
```

### Existing ADCS

No overlay was required. ADCS and web enrollment already exist on KINGSLANDING and BRAAVOS. The lab validates `adcs`, `certipy-find`, and `enum_ca`; ESC8 web enrollment was detected.

### Existing SQL topology

CASTELBLACK and BRAAVOS already run SQL Server 2019 Express on TCP 1433 and already had a real linked-server relationship.

`fixtures/goad-sql-overlay.ps1` uses SQL Server's supported single-user administrative recovery path to grant the appropriate domain administrator `sysadmin` in this private lab. `scripts/goad_sql_link_overlay.py` creates a random SQL login on BRAAVOS and a CASTELBLACK linked-login mapping without storing its password in the repository.

Validated modules:

- `enum_impersonate`
- `enum_links`
- `enum_logins`
- `mssql_priv` with `ACTION=enum_priv`
- `enable_cmdshell` enable and disable
- `exec_on_link`
- `link_enable_cmdshell` enable and disable
- `link_xpcmd`, returning `essos\sql_svc` from BRAAVOS

The validation sequence disables `xp_cmdshell` again after the canary.

Reset linked mapping and login:

```bash
python scripts/goad_sql_link_overlay.py remove
```

Reset SQL role changes on each server:

```powershell
# CASTELBLACK
C:\Windows\Temp\killshot-goad-sql-overlay.ps1 -Action Remove -DomainLogin 'NORTH\Administrator'
# BRAAVOS
C:\Windows\Temp\killshot-goad-sql-overlay.ps1 -Action Remove -DomainLogin 'ESSOS\Administrator'
```

## Existing-role validation

`goad_tier1_validation.py` ran 20 read-only module cases against roles already present in GOAD:

```text
18 passed
2 failed because NXC native WMI output retrieval failed
0 timed out
```

The two transport-limited modules are `test_connection` and `bitlocker`. Their remote commands need to be routed through Killshot's provider-backed NXC connection adapter to eliminate dependence on NXC's transient WMI output file.

## Requirements that need additional VMs/products

These cannot be honestly emulated by registry keys on the existing five hosts:

- Windows Server 2025 DC for `badsuccessor`
- genuine SCCM/ConfigMgr site for SCCM modules
- Veeam Backup & Replication server for `veeam`
- Windows client with KeePass for full `keepass_trigger`
- version-pinned legacy Teams client for `teams_localdb`
- RDCMan client and user-owned DPAPI artifact for `rdcman`
- Entra Connect server for `msol`
- Hyper-V host/guest pair for authoritative `hyperv-host`
- Wi-Fi-capable/Entra-connected client for `wifi` and `wam`
- isolated snapshot-only legacy VMs for vulnerability-specific modules such as MS17-010, SMBGhost, PrintNightmare, Zerologon, NoPac, and NTLM reflection

Those modules remain load/options validated until the necessary dedicated guests exist. Existing GOAD DCs are not downgraded or unpatched to manufacture CVE coverage.

## Evidence

- `results/goad/overlay-inventory.json`
- `results/goad/tier1/`
- `results/goad/overlay-modules/`
- `results/goad/domain-overlay/`
- `results/goad/mssql/`
- `results/goad/mssql/configured2/`
- `results/goad/mssql/linked-final/`
