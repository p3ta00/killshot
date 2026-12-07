import json, re, subprocess, sys
from collections import Counter
from pathlib import Path
import yaml
from killshot_cli import parse_args
ROOT=Path(__file__).resolve().parents[1]

def build(): subprocess.run([sys.executable,"scripts/build_killshot_wiki.py"],cwd=ROOT,check=True)

def smb_tree():
 cfg=yaml.safe_load((ROOT/"mkdocs.yml").read_text())
 return next(item["SMB"] for item in cfg["nav"] if "SMB" in item)

def categorized(tree):
 result={}
 for item in tree:
  label,value=next(iter(item.items()))
  if isinstance(value,list):
   for child in value:
    child_label,path=next(iter(child.items())); result[path]=(label,child_label)
 return result

def test_smb_is_nested_complete_unique_and_explicitly_reviewed():
 build(); tree=smb_tree(); assert isinstance(tree,list) and len(tree)>=9
 pages=categorized(tree); manifest=json.loads((ROOT/"wiki/manifest.json").read_text())
 expected=set(manifest["smb_builtin_pages"]+manifest["smb_compatibility_pages"])
 assert set(pages)==expected and len(pages)==len(expected)==130
 assert len(pages)==len(set(pages))
 source=(ROOT/"scripts/build_killshot_wiki.py").read_text()
 assert "SMB_REVIEWED" in source and "def smb_category" not in source


def test_known_modules_have_semantically_correct_categories():
 build(); pages=categorized(smb_tree())
 expected={
  "modules/killshot/printspoofer.md":"Host Survey & Privilege",
  "modules/killshot/winpeas.md":"Host Survey & Privilege",
  "modules/killshot/sharpup.md":"Host Survey & Privilege",
  "modules/killshot/sliver.md":"Callback & Delivery",
  "modules/killshot/ligolo-agent.md":"Callback & Delivery",
  "modules/native/add-computer.md":"AD & Account Operations",
  "modules/native/handlekatz.md":"Credential Access",
  "modules/native/nanodump.md":"Credential Access",
  "modules/native/ntds-dump-raw.md":"Credential Access",
  "modules/native/printerbug.md":"Vulnerability Checks",
  "modules/killshot/rubeus.md":"Kerberos",
  "modules/killshot/krbrelayup.md":"Kerberos",
  "modules/native/nopac.md":"Kerberos",
  "modules/native/timeroast.md":"Kerberos",
  "modules/killshot/sqlrecon.md":"Enumeration & Discovery",
  "modules/killshot/smb-shares.md":"Enumeration & Discovery",
 }
 for path,category in expected.items(): assert pages[path][0]==category,(path,pages[path])


def test_sidebar_labels_are_module_names_only():
 build(); pages=categorized(smb_tree())
 for path,(_,label) in pages.items():
  module="notepad++" if Path(path).stem=="notepad-2" else Path(path).stem
  assert label == module, (path, label, module)
  assert " — " not in label, (path, label)


def preflight(rel):
 text=(ROOT/"wiki"/rel).read_text(); a=text.index("## Enumerate before running"); b=text.index("## Examples")
 return text[a:b]


def test_preflights_are_specific_and_not_excessively_duplicated():
 build(); manifest=json.loads((ROOT/"wiki/manifest.json").read_text()); pages=manifest["smb_builtin_pages"]+manifest["smb_compatibility_pages"]
 bodies=[preflight(p) for p in pages]
 counts=Counter(bodies)
 assert max(counts.values())<=12,counts.most_common(3)
 for rel,body in zip(pages,bodies):
  assert "**Positive evidence:**" in body and "**Stop conditions:**" in body,rel
  assert "```bash" in body and "do not run" in body.lower(),rel


def test_family_specific_preflight_profiles():
 build()
 markers={
  "modules/killshot/rubeus.md":("Kerberos","logon session","domain"),
  "modules/killshot/certify.md":("certificate authorit","template","enum_ca"),
  "modules/killshot/smb-get.md":("exact share/path","smb-dir","read permission"),
  "modules/killshot/mimikatz.md":("process","privilege","user context"),
  "modules/killshot/printspoofer.md":("SeImpersonatePrivilege","service","OS/build"),
  "modules/killshot/canary.md":("routing","write access","callback"),
  "modules/native/printerbug.md":("spooler","protocol","safe"),
  "modules/native/add-computer.md":("machine-account quota","domain","computer account"),
 }
 for rel,required in markers.items():
  body=preflight(rel).lower()
  for marker in required: assert marker.lower() in body,(rel,marker)


def test_smb_native_preflight_and_examples_are_literal_parser_valid():
 build(); manifest=json.loads((ROOT/"wiki/manifest.json").read_text())
 bad=re.compile(r"TARGET|\bUSER\b|<[^>]+>|\[[^\]]+\]|NAME=VALUE|\b(?:PASS|PASSWORD|DOMAIN|COMMAND|VALUE)\b")
 for rel in manifest["smb_builtin_pages"]:
  text=(ROOT/"wiki"/rel).read_text(); blocks=re.findall(r"```bash\n(.*?)\n```",text[text.index("## Enumerate before running"):],re.S)
  assert blocks,rel
  for block in blocks:
   for command in block.splitlines():
    command=command.strip()
    if not command: continue
    assert not bad.search(command),(rel,command)
    parse_args(__import__("shlex").split(command)[1:])
