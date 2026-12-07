#!/usr/bin/env python3
"""Editable variable schemas for Donut-backed Killshot modules."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
import string


class ModuleSpecError(ValueError):
    pass


@dataclass(frozen=True)
class VariableSpec:
    name: str
    default: str = ""
    required: bool = False
    secret: bool = False
    description: str = ""


@dataclass(frozen=True)
class ToolModuleSpec:
    name: str
    tool: str
    template: str
    variables: dict[str, VariableSpec] = field(default_factory=dict)
    potato: bool = False
    detached: bool = False
    native: bool = True
    sensitive: bool = False
    result_file: str = ""
    fileless_template: str = ""
    success_patterns: tuple[str, ...] = ()
    failure_patterns: tuple[str, ...] = ()

    def render(self, assignments: dict[str, str], raw_override: str = "", *,
               fileless: bool = False) -> str:
        if raw_override:
            return raw_override
        unknown = sorted(set(assignments) - set(self.variables))
        if unknown:
            raise ModuleSpecError(
                f"unknown variable(s) for {self.name}: {', '.join(unknown)}"
            )
        values = {name: variable.default for name, variable in self.variables.items()}
        values.update(assignments)
        missing = [
            name for name, variable in self.variables.items()
            if variable.required and not values.get(name, "").strip()
        ]
        if missing:
            raise ModuleSpecError(
                f"missing required variable(s) for {self.name}: {', '.join(missing)}"
            )
        template = self.fileless_template if fileless and self.fileless_template else self.template
        return " ".join(template.format(**values).split())


def parse_assignments(items: list[str] | None) -> dict[str, str]:
    result: dict[str, str] = {}
    for item in items or []:
        if "=" not in item:
            raise ModuleSpecError(f"module variable must use NAME=VALUE: {item}")
        name, value = item.split("=", 1)
        name = name.strip()
        if not name:
            raise ModuleSpecError("module variable name cannot be empty")
        result[name] = value
    return result


def _load() -> dict[str, ToolModuleSpec]:
    path = Path(__file__).with_name("modules") / "tool_modules.json"
    raw = json.loads(path.read_text(encoding="utf-8"))
    result: dict[str, ToolModuleSpec] = {}
    formatter = string.Formatter()
    for name, item in raw.items():
        variables = {
            variable_name: VariableSpec(variable_name, **settings)
            for variable_name, settings in item.get("variables", {}).items()
        }
        template_fields = {
            field_name
            for template_name in ("template", "fileless_template")
            for _literal, field_name, _format, _conversion
            in formatter.parse(item.get(template_name, "")) if field_name
        }
        undeclared = template_fields - set(variables)
        if undeclared:
            raise ModuleSpecError(
                f"{name} template uses undeclared variables: {', '.join(sorted(undeclared))}"
            )
        result[name] = ToolModuleSpec(
            name=name, tool=item["tool"], template=item.get("template", ""),
            variables=variables, potato=bool(item.get("potato")),
            detached=bool(item.get("detached")), native=bool(item.get("native", True)),
            sensitive=bool(item.get("sensitive")),
            result_file=item.get("result_file", ""),
            fileless_template=item.get("fileless_template", ""),
            success_patterns=tuple(item.get("success_patterns", ())),
            failure_patterns=tuple(item.get("failure_patterns", ())),
        )
    return result


TOOL_MODULE_SPECS = _load()


def get_tool_module_spec(name: str) -> ToolModuleSpec:
    try:
        return TOOL_MODULE_SPECS[name.lower()]
    except KeyError as exc:
        raise ModuleSpecError(f"no tool module specification for {name}") from exc
