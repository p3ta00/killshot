# Troubleshooting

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
