"""Offline, import-free discovery and compatibility reporting for NetExec modules."""

from __future__ import annotations

import ast
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class NxcModuleRouting:
    """Static connection-hook usage found in one NXC module."""

    route: str
    generic_hooks: tuple[str, ...]
    native_operations: tuple[str, ...]


_GENERIC_EXECUTION_HOOKS = frozenset({"execute", "ps_execute", "powershell", "execute_ps"})
_GENERIC_STAGE_HOOKS = frozenset({"upload_file", "stage"})
_GENERIC_HOOKS = _GENERIC_EXECUTION_HOOKS | _GENERIC_STAGE_HOOKS


def classify_nxc_module_source(source: str, *, filename: str = "<module>") -> NxcModuleRouting:
    """Classify NXC connection calls using AST only; source is never executed."""
    tree = ast.parse(source, filename=filename)
    module_class = next(
        (node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "NXCModule"),
        None,
    )
    if module_class is None:
        return NxcModuleRouting("native-protocol", (), ())

    generic: set[str] = set()
    native: set[str] = set()
    for function in (
        node for node in module_class.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    ):
        connection_names = {
            argument.arg for argument in (*function.args.posonlyargs, *function.args.args, *function.args.kwonlyargs)
            if argument.arg in {"connection", "conn"}
        }
        if not connection_names:
            continue
        for node in ast.walk(function):
            if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
                continue
            if not isinstance(node.func.value, ast.Name) or node.func.value.id not in connection_names:
                continue
            method = node.func.attr
            (generic if method in _GENERIC_HOOKS else native).add(method)

    route = "mixed" if generic and native else "provider-compatible" if generic else "native-protocol"
    return NxcModuleRouting(route, tuple(sorted(generic)), tuple(sorted(native)))


def classify_nxc_module_path(path: Path) -> NxcModuleRouting | None:
    """Classify one source file, returning ``None`` for unreadable/invalid source."""
    try:
        return classify_nxc_module_source(path.read_text(encoding="utf-8"), filename=str(path))
    except (OSError, UnicodeError, SyntaxError):
        return None


@dataclass(frozen=True)
class NxcModuleInfo:
    name: str
    description: str
    supported_protocols: tuple[str, ...]
    options_help: str
    path: Path


def _literal_assignments(node: ast.ClassDef) -> dict[str, object]:
    values: dict[str, object] = {}
    for statement in node.body:
        if not isinstance(statement, (ast.Assign, ast.AnnAssign)):
            continue
        targets = statement.targets if isinstance(statement, ast.Assign) else [statement.target]
        value = statement.value
        if value is None:
            continue
        for target in targets:
            if isinstance(target, ast.Name):
                try:
                    values[target.id] = ast.literal_eval(value)
                except (ValueError, TypeError):
                    pass
    return values


def _read_module(path: Path) -> NxcModuleInfo | None:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except (OSError, UnicodeError, SyntaxError):
        return None
    module_class = next(
        (node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "NXCModule"),
        None,
    )
    if module_class is None:
        return None
    values = _literal_assignments(module_class)
    name = values.get("name")
    description = values.get("description")
    protocols = values.get("supported_protocols")
    if not isinstance(name, str) or not isinstance(description, str):
        return None
    if not isinstance(protocols, (list, tuple)) or not all(isinstance(item, str) for item in protocols):
        return None
    options = next(
        (
            ast.get_docstring(node, clean=True) or ""
            for node in module_class.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "options"
        ),
        "",
    )
    return NxcModuleInfo(name, description, tuple(protocols), options, path)


def default_nxc_module_paths() -> list[Path]:
    """Return deterministic source locations without importing NetExec."""
    configured = os.environ.get("KILLSHOT_NXC_MODULE_PATH", "")
    paths = [Path(item).expanduser() for item in configured.split(os.pathsep) if item]
    version = f"python{sys.version_info.major}.{sys.version_info.minor}"
    paths.extend((
        Path.home() / ".local" / "lib" / version / "site-packages" / "nxc" / "modules",
        Path(sys.prefix) / "lib" / version / "site-packages" / "nxc" / "modules",
        Path("/usr/lib/python3/dist-packages/nxc/modules"),
    ))
    return paths


def discover_nxc_modules(paths: Iterable[Path]) -> dict[str, NxcModuleInfo]:
    """Return module metadata by parsing source only; module code is never imported."""
    modules: dict[str, NxcModuleInfo] = {}
    for requested_directory in paths:
        directory = Path(requested_directory)
        source_modules = directory / "nxc" / "modules"
        if source_modules.is_dir():
            directory = source_modules
        if not directory.is_dir():
            continue
        for path in sorted(directory.glob("*.py")):
            if path.name == "example_module.py":
                continue
            info = _read_module(path)
            if info is not None:
                modules[info.name] = info
    return modules


def build_nxc_routing_report(paths: Iterable[Path]) -> dict[str, dict[str, object]]:
    """Report provider-compatible, native, and mixed modules without imports."""
    report: dict[str, dict[str, object]] = {}
    for name, info in sorted(discover_nxc_modules(paths).items()):
        routing = classify_nxc_module_path(info.path)
        if routing is None:
            continue
        report[name] = {
            "route": routing.route,
            "generic_hooks": list(routing.generic_hooks),
            "native_operations": list(routing.native_operations),
            "path": str(info.path),
        }
    return report


def _manifest_modules(modules: dict[str, NxcModuleInfo]) -> dict[str, dict[str, object]]:
    return {
        name: {
            "description": info.description,
            "protocols": list(info.supported_protocols),
            "options_help": info.options_help,
            "path": str(info.path),
        }
        for name, info in sorted(modules.items())
    }


def build_nxc_compatibility_manifest(
    installed_paths: Iterable[Path],
    upstream_paths: Iterable[Path] | None = None,
    *,
    installed_version: str | None = None,
    upstream_version: str | None = None,
) -> dict[str, object]:
    """Build a JSON-serializable installed catalog and optional upstream drift result.

    Source files are parsed with :mod:`ast`; they are never imported or executed.
    """
    installed = _manifest_modules(discover_nxc_modules(installed_paths))
    manifest: dict[str, object] = {
        "schema_version": 1,
        "installed": {
            "version": installed_version,
            "count": len(installed),
            "modules": installed,
        },
        "upstream": None,
        "drift": None,
    }
    if upstream_paths is None:
        return manifest

    upstream = _manifest_modules(discover_nxc_modules(upstream_paths))
    installed_names = set(installed)
    upstream_names = set(upstream)
    comparable_fields = ("description", "protocols", "options_help")
    changed = sorted(
        name
        for name in installed_names & upstream_names
        if any(installed[name][field] != upstream[name][field] for field in comparable_fields)
    )
    manifest["upstream"] = {
        "version": upstream_version,
        "count": len(upstream),
        "modules": upstream,
    }
    manifest["drift"] = {
        "version_mismatch": (
            installed_version != upstream_version
            if installed_version is not None and upstream_version is not None
            else None
        ),
        "missing_from_installed": sorted(upstream_names - installed_names),
        "installed_only": sorted(installed_names - upstream_names),
        "metadata_changed": changed,
    }
    return manifest


def render_nxc_drift_report(manifest: dict[str, object]) -> str:
    """Render a concise human-readable report from a compatibility manifest."""
    installed = manifest["installed"]
    assert isinstance(installed, dict)
    installed_version = installed.get("version") or "unknown version"
    lines = [f"Installed NetExec: {installed_version} ({installed['count']} modules)"]
    upstream = manifest.get("upstream")
    drift = manifest.get("drift")
    if not isinstance(upstream, dict) or not isinstance(drift, dict):
        lines.append("Latest upstream comparison: not configured")
        return "\n".join(lines)

    upstream_version = upstream.get("version") or "unknown version"
    lines.append(f"Latest upstream: {upstream_version} ({upstream['count']} modules)")
    labels = (
        ("Missing latest modules", "missing_from_installed"),
        ("Installed-only modules", "installed_only"),
        ("Metadata changed", "metadata_changed"),
    )
    for label, key in labels:
        names = drift[key]
        lines.append(f"{label} ({len(names)}): {', '.join(names) if names else 'none'}")
    version_mismatch = drift.get("version_mismatch")
    lines.append(
        "Version drift: "
        + ("yes" if version_mismatch is True else "no" if version_mismatch is False else "unknown")
    )
    return "\n".join(lines)
