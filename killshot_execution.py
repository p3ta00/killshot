"""Swappable execution and staging providers for Killshot transports."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Protocol

@dataclass(frozen=True)
class ExecutionRequest:
    command: str
    powershell: bool = False
    timeout: int | None = None
    no_output: bool = False

@dataclass(frozen=True)
class ExecutionResult:
    output: str
    returncode: int
    stdout: str = ""
    stderr: str = ""

    @property
    def normalized_output(self) -> str:
        """Provider-normalized output; ``output`` remains a compatibility alias."""
        return self.output

@dataclass(frozen=True)
class StageRequest:
    local: Path
    remote: str

class ExecutionProvider(Protocol):
    def execute(self, request: ExecutionRequest) -> ExecutionResult: ...


class StageProvider(Protocol):
    def stage(self, request: StageRequest) -> None: ...


class NetExecProvider:
    """Use Killshot's existing transparent NetExec transport."""
    def __init__(
        self,
        run: Callable,
        upload: Callable[[Path, str], None],
        normalize: Callable[[str], str] | None = None,
    ):
        self._run = run
        self._upload = upload
        self._normalize = normalize or (lambda text: text)

    def execute(self, request: ExecutionRequest) -> ExecutionResult:
        flag = "-X" if request.powershell else "-x"
        args = (["--no-output"] if request.no_output else []) + [flag, request.command]
        completed = self._run(args, timeout=request.timeout)
        stdout = completed.stdout or ""
        stderr = completed.stderr or ""
        output = self._normalize(stdout + stderr)
        return ExecutionResult(
            output=output,
            returncode=completed.returncode,
            stdout=stdout,
            stderr=stderr,
        )

    def stage(self, request: StageRequest) -> None:
        self._upload(request.local, request.remote)
