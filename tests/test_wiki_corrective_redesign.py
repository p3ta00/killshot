import json, re, shlex, subprocess, sys
from pathlib import Path
import yaml
ROOT=Path(__file__).resolve().parents[1]

def build(): subprocess.run([sys.executable,"scripts/build_killshot_wiki.py"],cwd=ROOT,check=True)

def bash_commands(text): return re.findall(r"```bash\n([^`]+?)\n```",text,re.S)

def test_explicit_task_first_built_navigation():
 build(); cfg=yaml.safe_load((ROOT/"mkdocs.yml").read_text()); nav=cfg["nav"]
 labels=[next(iter(x)) for x in nav]
 assert labels[:9]==["Home","Getting Started","SMB","LDAP Tasks","WINRM Tasks","MSSQL Tasks","SSH Tasks","RDP Tasks","Sliver & Tunneling"]
 assert isinstance(next(item["SMB"] for item in nav if "SMB" in item),list)
 assert labels[-1]=="Reference Index"
 flat=json.dumps(nav)
 primary=json.dumps(nav[:-1]); assert "modules/killshot/index.md" not in primary and "modules/native/index.md" not in primary

def test_every_builtin_action_uses_audited_literal_parser_valid_command():
 build(); audit=json.loads((ROOT/"fixtures/killshot_builtin_exact_syntax_audit.json").read_text())
 assert audit["module_count"]==60 and len(audit["parser_validation"])==90
 for m in audit["modules"]:
  text=(ROOT/"wiki/modules/killshot"/(m["module"]+".md")).read_text()
  for action,cmd in m["exact_commands"].items(): assert cmd in bash_commands(text),(m["module"],action)
 commands=[c.strip() for p in (ROOT/"wiki/modules/killshot").glob("*.md") for c in bash_commands(p.read_text())]
 assert len(commands)>=90
 bad=re.compile(r"TARGET|\bUSER\b|<[^>]+>|\[[^\]]+\]|NAME=VALUE|\|(?:-p|-H|-k)")
 assert not [(c,bad.search(c).group()) for c in commands if bad.search(c)]

def test_compatibility_is_exact_or_explicitly_unavailable_and_catalogs_clickable():
 build(); audit=json.loads((ROOT/"fixtures/nxc-exact-syntax-audit.json").read_text())
 for m in audit["modules"]:
  slug=re.sub(r"[^a-z0-9_-]", "-", m["module"].lower()).strip("-"); p=ROOT/"wiki/modules/native"/(slug+".md"); text=p.read_text()
  if m["exact_runnable_killshot_commands"]: assert "Runnable compatibility command" in text and bash_commands(text)
  else: assert "Not runnable through Killshot" in text and not bash_commands(text)
 for rel in ("modules/builtins.md","modules/killshot/index.md","modules/native/index.md"):
  text=(ROOT/"wiki"/rel).read_text(); assert "| [`" in text

def test_tokyo_night_local_palette_and_manifest_counts():
 build(); css=(ROOT/"wiki/assets/killshot.css").read_text()
 for token in ("--tokyo-bg: #1a1b26","--tokyo-blue: #7aa2f7","--tokyo-cyan: #7dcfff","--tokyo-magenta: #bb9af7","--tokyo-fg: #c0caf5"): assert token in css
 m=json.loads((ROOT/"wiki/manifest.json").read_text()); assert m["theme"]=="tokyo-night-neon-local"
 assert m["builtins_exact_commands"]==90 and m["compatibility_modules"]==125
 assert m["compatibility_runnable"]+m["compatibility_unavailable"]==125


def test_tokyo_theme_has_no_legacy_light_primary_colors_and_neon_states():
 build(); css=(ROOT/"wiki/assets/killshot.css").read_text().lower()
 forbidden=("color-scheme: light","#fff","#ffffff","#f7f7f8","#e7e7e9","#242428","#18181b","#17171a","rgba(255,255,255")
 assert not [token for token in forbidden if token in css]
 for selector in (":hover",":focus-visible","::selection",".mobile-nav-toggle",".site-sidebar"):
  assert selector in css
 for color in ("var(--tokyo-cyan)","var(--tokyo-magenta)","var(--tokyo-green)"):
  assert color in css


def test_all_audited_commands_and_conditional_variants_are_on_module_and_task_pages():
 build(); audit=json.loads((ROOT/"fixtures/killshot_builtin_exact_syntax_audit.json").read_text())
 manifest=json.loads((ROOT/"wiki/manifest.json").read_text()); smb_names={Path(p).stem for p in manifest["smb_builtin_pages"]}
 task_text="\n".join(p.read_text() for p in (ROOT/"wiki/tasks").glob("*.md"))
 exact=variants=0
 for module in audit["modules"]:
  detail=(ROOT/"wiki/modules/killshot"/(module["module"]+".md")).read_text()
  for command in module["exact_commands"].values():
   exact+=1; assert command in bash_commands(detail)
   if module["module"] not in smb_names: assert command in bash_commands(task_text)
  for command in module["conditional_variant_commands"]:
   variants+=1; assert command in bash_commands(detail),(module["module"],command)
   if module["module"] not in smb_names: assert command in bash_commands(task_text),(module["module"],command)
   args=shlex.split(command)[1:]
   from killshot_cli import parse_args
   parsed=parse_args(args)
   assert parsed.module==module["module"]
   prefix=detail[:detail.index(command)]
   heading=re.findall(r"^### (.+)$",prefix,re.M)[-1]
   assert "variant" not in heading.lower() and len(heading.split())>=2,heading
 assert exact==90 and variants==11


def test_builtin_usage_and_all_copyable_blocks_are_literal_and_placeholder_free():
 build()
 pages=list((ROOT/"wiki/modules/killshot").glob("*.md"))+list((ROOT/"wiki/tasks").glob("*.md"))
 bad=re.compile(r"TARGET|\bUSER\b|<[^>]+>|\[[^\]]+\]|NAME=VALUE|\|(?:-p|-H|-k)|\b(?:PASS|PASSWORD|DOMAIN|COMMAND|VALUE)\b")
 violations=[]
 for page in pages:
  text=page.read_text()
  if page.parent.name=="killshot" and page.name!="index.md":
   usage=text.split("## Usage",1)[1].split("## Supported Protocols",1)[0]
   assert "```" not in usage,page
   assert "Examples" in usage and "literal" in usage.lower(),page
  for block in bash_commands(text):
   if bad.search(block): violations.append((str(page.relative_to(ROOT)),block,bad.search(block).group()))
 assert not violations
