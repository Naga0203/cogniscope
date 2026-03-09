from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

import requests

from .exceptions import CogniscopeAPIError
from .types import JSONDict, StepResult, ToolCallResult, TraceResult


def _iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


class CogniscopeClient:
    """Python telemetry client for Cogniscope ingestion APIs."""

    def __init__(
        self,
        base_url: str,
        api_key: str,
        timeout: float = 10.0,
        session: requests.Session | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self.session = session or requests.Session()
        self.session.headers.update(
            {
                "X-API-Key": api_key,
                "Content-Type": "application/json",
            }
        )

    def _post(self, path: str, payload: JSONDict | None = None) -> JSONDict:
        url = f"{self.base_url}/{path.lstrip('/')}"
        response = self.session.post(url, json=payload or {}, timeout=self.timeout)

        if response.status_code >= 400:
            message = response.text
            raise CogniscopeAPIError(f"{response.status_code} {response.reason}: {message}")

        if not response.content:
            return {}

        return response.json()

    def start_trace(
        self,
        agent_name: str,
        run_id: str | UUID | None = None,
        metadata: JSONDict | None = None,
        status: str = "running",
        started_at: datetime | None = None,
    ) -> str:
        payload: JSONDict = {
            "agent_name": agent_name,
            "status": status,
        }

        if run_id is not None:
            payload["run_id"] = str(run_id)
        if metadata is not None:
            payload["metadata"] = metadata
        if started_at is not None:
            payload["started_at"] = _iso(started_at)

        data = self._post("ingest/traces/start", payload)
        result = TraceResult(run_id=data["run_id"], created=data.get("created"))
        return result.run_id

    def log_step(
        self,
        run_id: str | UUID,
        step_type: str,
        name: str | None = None,
        prompt: str | None = None,
        response: str | None = None,
        model_name: str | None = None,
        index: int | None = None,
        parent_step_id: str | UUID | None = None,
        status: str = "success",
        latency_ms: int | None = None,
        input_tokens: int | None = None,
        output_tokens: int | None = None,
        total_tokens: int | None = None,
        cost_usd: float | None = None,
        started_at: datetime | None = None,
        finished_at: datetime | None = None,
        metadata: JSONDict | None = None,
    ) -> str:
        payload: JSONDict = {
            "step_type": step_type,
            "status": status,
        }

        if name is not None:
            payload["name"] = name
        if prompt is not None:
            payload["prompt"] = prompt
        if response is not None:
            payload["response"] = response
        if model_name is not None:
            payload["model_name"] = model_name
        if index is not None:
            payload["index"] = index
        if parent_step_id is not None:
            payload["parent_step_id"] = str(parent_step_id)
        if latency_ms is not None:
            payload["latency_ms"] = latency_ms
        if input_tokens is not None:
            payload["input_tokens"] = input_tokens
        if output_tokens is not None:
            payload["output_tokens"] = output_tokens
        if total_tokens is not None:
            payload["total_tokens"] = total_tokens
        if cost_usd is not None:
            payload["cost_usd"] = cost_usd
        if started_at is not None:
            payload["started_at"] = _iso(started_at)
        if finished_at is not None:
            payload["finished_at"] = _iso(finished_at)
        if metadata is not None:
            payload["metadata"] = metadata

        data = self._post(f"ingest/traces/{run_id}/steps", payload)
        result = StepResult(run_id=data["run_id"], step_id=data["step_id"])
        return result.step_id

    def record_tool_call(
        self,
        run_id: str | UUID,
        tool_name: str,
        step_id: str | UUID | None = None,
        input_payload: JSONDict | None = None,
        output_payload: JSONDict | None = None,
        execution_time_ms: int | None = None,
        status: str = "success",
        error_message: str | None = None,
        called_at: datetime | None = None,
    ) -> str:
        payload: JSONDict = {
            "tool_name": tool_name,
            "status": status,
        }

        if step_id is not None:
            payload["step_id"] = str(step_id)
        if input_payload is not None:
            payload["input_payload"] = input_payload
        if output_payload is not None:
            payload["output_payload"] = output_payload
        if execution_time_ms is not None:
            payload["execution_time_ms"] = execution_time_ms
        if error_message is not None:
            payload["error_message"] = error_message
        if called_at is not None:
            payload["called_at"] = _iso(called_at)

        data = self._post(f"ingest/traces/{run_id}/tools", payload)
        result = ToolCallResult(run_id=data["run_id"], tool_call_id=data["tool_call_id"])
        return result.tool_call_id
    def log_evaluation(
        self,
        run_id: str | UUID,
        method: str,
        score: float,
        step_id: str | UUID | None = None,
        passed: bool = False,
        rationale: str | None = None,
        evaluator_model: str | None = None,
        metadata: JSONDict | None = None,
    ) -> str:
        payload: JSONDict = {
            "method": method,
            "score": score,
            "passed": passed,
        }

        if step_id is not None:
            payload["step_id"] = str(step_id)
        if rationale is not None:
            payload["rationale"] = rationale
        if evaluator_model is not None:
            payload["evaluator_model"] = evaluator_model
        if metadata is not None:
            payload["metadata"] = metadata

        data = self._post(f"ingest/traces/{run_id}/evaluations", payload)
        return data["evaluation_id"]

    def end_trace(
        self,
        run_id: str | UUID,
        status: str = "success",
        ended_at: datetime | None = None,
        total_latency_ms: int | None = None,
        input_tokens: int | None = None,
        output_tokens: int | None = None,
        total_tokens: int | None = None,
        total_cost_usd: float | None = None,
        error_message: str | None = None,
        metadata: JSONDict | None = None,
    ) -> TraceResult:
        payload: JSONDict = {
            "status": status,
        }

        if ended_at is not None:
            payload["ended_at"] = _iso(ended_at)
        if total_latency_ms is not None:
            payload["total_latency_ms"] = total_latency_ms
        if input_tokens is not None:
            payload["input_tokens"] = input_tokens
        if output_tokens is not None:
            payload["output_tokens"] = output_tokens
        if total_tokens is not None:
            payload["total_tokens"] = total_tokens
        if total_cost_usd is not None:
            payload["total_cost_usd"] = total_cost_usd
        if error_message is not None:
            payload["error_message"] = error_message
        if metadata is not None:
            payload["metadata"] = metadata

        data = self._post(f"ingest/traces/{run_id}/end", payload)
        return TraceResult(run_id=data["run_id"])


class TraceContext:
    """Context-manager helper that auto-closes runs."""

    def __init__(
        self,
        client: CogniscopeClient,
        agent_name: str,
        metadata: JSONDict | None = None,
        auto_end: bool = True,
    ) -> None:
        self.client = client
        self.agent_name = agent_name
        self.metadata = metadata or {}
        self.auto_end = auto_end
        self.run_id: str | None = None

    def __enter__(self) -> "TraceContext":
        self.run_id = self.client.start_trace(agent_name=self.agent_name, metadata=self.metadata)
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if not self.auto_end or self.run_id is None:
            return None

        if exc is None:
            self.client.end_trace(run_id=self.run_id, status="success")
        else:
            self.client.end_trace(
                run_id=self.run_id,
                status="failed",
                error_message=str(exc),
            )
        return None

    def step(self, **kwargs: Any) -> str:
        if self.run_id is None:
            raise RuntimeError("Trace has not been started.")
        return self.client.log_step(run_id=self.run_id, **kwargs)

    def tool_call(self, **kwargs: Any) -> str:
        if self.run_id is None:
            raise RuntimeError("Trace has not been started.")
        return self.client.record_tool_call(run_id=self.run_id, **kwargs)

    def evaluation(self, **kwargs: Any) -> str:
        if self.run_id is None:
            raise RuntimeError("Trace has not been started.")
        return self.client.log_evaluation(run_id=self.run_id, **kwargs)
