"""Provider-aware facade for an already-authenticated native NetExec connection."""

from __future__ import annotations

from os import PathLike
from pathlib import Path
from typing import Any

from killshot_execution import ExecutionProvider, ExecutionRequest, StageProvider, StageRequest


class UnsupportedProviderTranslation(ValueError):
    """A native call cannot be represented faithfully by a provider request."""


class NxcConnectionAdapter:
    """Route only generic execution/staging hooks and delegate everything else.

    When the relevant provider is absent, the wrapped connection remains completely
    native.  Protocol-specific methods are intentionally resolved by ``__getattr__``.
    """

    def __init__(
        self,
        connection: object,
        *,
        execution_provider: ExecutionProvider | None = None,
        stage_provider: StageProvider | None = None,
    ) -> None:
        self._connection = connection
        self._execution_provider = execution_provider
        self._stage_provider = stage_provider

    def __getattr__(self, name: str) -> Any:
        return getattr(self._connection, name)

    def execute(self, command: str, *args: object, **kwargs: object) -> Any:
        if self._execution_provider is None:
            return self._connection.execute(command, *args, **kwargs)  # type: ignore[attr-defined]
        return self._provider_execute(command, False, args, kwargs)

    def ps_execute(self, command: str, *args: object, **kwargs: object) -> Any:
        if self._execution_provider is None:
            return self._connection.ps_execute(command, *args, **kwargs)  # type: ignore[attr-defined]
        return self._provider_execute(command, True, args, kwargs)

    def powershell(self, command: str, *args: object, **kwargs: object) -> Any:
        if self._execution_provider is None:
            return self._connection.powershell(command, *args, **kwargs)  # type: ignore[attr-defined]
        return self._provider_execute(command, True, args, kwargs)

    def execute_ps(self, command: str, *args: object, **kwargs: object) -> Any:
        if self._execution_provider is None:
            return self._connection.execute_ps(command, *args, **kwargs)  # type: ignore[attr-defined]
        return self._provider_execute(command, True, args, kwargs)

    def _provider_execute(
        self,
        command: str,
        powershell: bool,
        args: tuple[object, ...],
        kwargs: dict[str, object],
    ) -> str:
        if not isinstance(command, str):
            raise UnsupportedProviderTranslation("command must be text")
        if len(args) > 1:
            raise UnsupportedProviderTranslation("unsupported positional execution arguments")
        if args and "get_output" in kwargs:
            raise UnsupportedProviderTranslation("get_output was supplied twice")
        get_output = args[0] if args else kwargs.pop("get_output", False)
        if not isinstance(get_output, bool):
            raise UnsupportedProviderTranslation("get_output must be boolean")
        timeout = kwargs.pop("timeout", None)
        if timeout is not None and (not isinstance(timeout, int) or isinstance(timeout, bool)):
            raise UnsupportedProviderTranslation("timeout must be an integer or None")
        if kwargs:
            names = ", ".join(sorted(kwargs))
            raise UnsupportedProviderTranslation(f"unsupported execution options: {names}")
        assert self._execution_provider is not None
        result = self._execution_provider.execute(
            ExecutionRequest(command=command, powershell=powershell, timeout=timeout)
        )
        # Native NXC generic execution hooks return their captured text.  A provider
        # cannot faithfully emulate transport-specific method selection or flags,
        # which are rejected above rather than silently ignored.
        return result.output if get_output else None

    def upload_file(self, local: str | PathLike[str], remote: str) -> Any:
        if self._stage_provider is None:
            return self._connection.upload_file(local, remote)  # type: ignore[attr-defined]
        if not isinstance(local, (str, PathLike)):
            raise UnsupportedProviderTranslation("upload source must be a local filesystem path")
        if not isinstance(remote, str):
            raise UnsupportedProviderTranslation("upload destination must be text")
        self._stage_provider.stage(StageRequest(local=Path(local), remote=remote))
        return None

    def stage(self, local: str | PathLike[str], remote: str) -> Any:
        """Explicit provider staging hook for provider-aware modules."""
        if self._stage_provider is None:
            native = getattr(self._connection, "stage", None)
            if native is None:
                raise UnsupportedProviderTranslation("wrapped connection has no native stage method")
            return native(local, remote)
        return self.upload_file(local, remote)
