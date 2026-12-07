#!/usr/bin/env python3
"""Declarative module catalog for the Killshot operations UI.

Only read-only actions are executable. High-impact credential and ticket
operations are represented as blocked capabilities so the UI cannot silently
turn a target profile into authority for unrelated actions.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class FormField:
    name: str
    label: str
    required: bool = True
    secret: bool = False
    default: str = ""
    choices: tuple[str, ...] = ()


@dataclass(frozen=True)
class ModuleAction:
    name: str
    label: str
    command: str = ""
    fields: tuple[FormField, ...] = ()
    executable: bool = True
    reason: str = ""


@dataclass(frozen=True)
class ModuleDefinition:
    name: str
    label: str
    category: str
    description: str
    actions: tuple[ModuleAction, ...] = field(default_factory=tuple)


MODULES = (
    ModuleDefinition(
        name="situational-awareness",
        label="Situational Awareness BOFs",
        category="read-only",
        description="Reflektor-backed host inventory commands.",
        actions=(
            ModuleAction("whoami", "Identity and token", "sa-whoami"),
            ModuleAction("ipconfig", "Network configuration", "sa-ipconfig"),
            ModuleAction("environment", "Process environment", "sa-env"),
            ModuleAction("arp", "ARP cache", "sa-arp"),
            ModuleAction("routes", "Routing table", "sa-routeprint"),
            ModuleAction("tasklist", "Process inventory", "sa-tasklist --resource '\\\\.\\root\\cimv2'"),
        ),
    ),
    ModuleDefinition(
        name="seatbelt",
        label="Seatbelt Survey",
        category="read-only",
        description="Form presets for a transparent host survey; execution adapter is not enabled yet.",
        actions=(
            ModuleAction(
                "survey", "Select survey group", executable=False,
                fields=(FormField("group", "Seatbelt group", choices=("system", "user", "misc", "all"), default="system"),),
                reason="Seatbelt delivery adapter is not enabled; use SA BOFs for the current read-only workflow.",
            ),
        ),
    ),
    ModuleDefinition(
        name="mimikatz",
        label="Mimikatz",
        category="credential-access",
        description="Credential-access capability is intentionally blocked in autonomous mode.",
        actions=(ModuleAction("blocked", "Credential operations", executable=False,
                              reason="Autonomous credential dumping is not available in Killshot Ops."),),
    ),
    ModuleDefinition(
        name="rubeus",
        label="Rubeus",
        category="ticket-operations",
        description="Kerberos ticket-forging capability is intentionally blocked in autonomous mode.",
        actions=(ModuleAction("blocked", "Golden/silver ticket operations", executable=False,
                              reason="Guided ticket forging is not available in Killshot Ops."),),
    ),
)


def get_module(name: str) -> ModuleDefinition:
    for module in MODULES:
        if module.name == name:
            return module
    raise KeyError(name)
