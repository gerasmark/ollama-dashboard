from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any


def status_class(status_code: int) -> str:
    return f"{status_code // 100}xx"


def extract_requested_model(content_type: str | None, body: bytes) -> str:
    if not body:
        return "unknown"
    if not content_type or "json" not in content_type.lower():
        return "unknown"
    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return "unknown"
    if not isinstance(payload, dict):
        return "unknown"
    model = payload.get("model")
    if not model:
        return "unknown"
    return str(model)


def forwarded_headers(raw_headers: list[tuple[bytes, bytes]]) -> dict[str, str]:
    headers: dict[str, str] = {}
    skipped = {"host", "content-length", "connection", "accept-encoding"}
    for key, value in raw_headers:
        header_name = key.decode("latin1").lower()
        if header_name in skipped:
            continue
        headers[header_name] = value.decode("latin1")
    return headers


def _safe_int(value: Any) -> int:
    if value in (None, ""):
        return 0
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _ns_to_seconds(value: Any) -> float:
    if value in (None, ""):
        return 0.0
    try:
        return float(value) / 1_000_000_000
    except (TypeError, ValueError):
        return 0.0


@dataclass(slots=True)
class FinalPayloadMetrics:
    model: str
    prompt_tokens: int
    completion_tokens: int
    total_duration_seconds: float
    load_duration_seconds: float
    prompt_eval_duration_seconds: float
    eval_duration_seconds: float


class ResponseMetricsParser:
    def __init__(self, requested_model: str, max_captured_line_bytes: int) -> None:
        self._requested_model = requested_model
        self._max_captured_line_bytes = max_captured_line_bytes
        self._buffer = ""
        self._response_model = requested_model
        self._final_payload: dict[str, Any] | None = None
        self._finalized_metrics: FinalPayloadMetrics | None = None
        self._is_finalized = False

    def push(self, chunk: bytes) -> None:
        if not chunk:
            return
        self._buffer += chunk.decode("utf-8", errors="ignore")
        while "\n" in self._buffer:
            line, self._buffer = self._buffer.split("\n", 1)
            self._consume_line(line)
        if len(self._buffer.encode("utf-8", errors="ignore")) > self._max_captured_line_bytes:
            self._buffer = self._buffer[-self._max_captured_line_bytes :]

    def finalize(self) -> FinalPayloadMetrics | None:
        if self._is_finalized:
            return self._finalized_metrics
        if self._buffer.strip():
            self._consume_line(self._buffer.strip())
        self._buffer = ""
        payload = self._final_payload
        self._is_finalized = True
        if not payload:
            return None
        model = str(payload.get("model") or self._response_model or self._requested_model or "unknown")
        self._finalized_metrics = FinalPayloadMetrics(
            model=model,
            prompt_tokens=_safe_int(payload.get("prompt_eval_count")),
            completion_tokens=_safe_int(payload.get("eval_count")),
            total_duration_seconds=_ns_to_seconds(payload.get("total_duration")),
            load_duration_seconds=_ns_to_seconds(payload.get("load_duration")),
            prompt_eval_duration_seconds=_ns_to_seconds(payload.get("prompt_eval_duration")),
            eval_duration_seconds=_ns_to_seconds(payload.get("eval_duration")),
        )
        return self._finalized_metrics

    def _consume_line(self, line: str) -> None:
        line = line.strip()
        if not line or not line.startswith("{"):
            return
        try:
            payload = json.loads(line)
        except json.JSONDecodeError:
            return
        if not isinstance(payload, dict):
            return
        if payload.get("model"):
            self._response_model = str(payload["model"])
        if payload.get("done") is True:
            self._final_payload = payload
