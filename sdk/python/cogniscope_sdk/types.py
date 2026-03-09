from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class TraceResult:
    run_id: str
    created: bool | None = None


@dataclass(slots=True)
class StepResult:
    run_id: str
    step_id: str


@dataclass(slots=True)
class ToolCallResult:
    run_id: str
    tool_call_id: str


JSONDict = dict[str, Any]