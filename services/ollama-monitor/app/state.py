from __future__ import annotations

import asyncio
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any

import httpx

from app.metrics import (
    INSTALLED_MODEL_SIZE_BYTES,
    INSTALLED_MODELS,
    LOADED_MODEL,
    LOADED_MODEL_EXPIRES_AT,
    LOADED_MODEL_SIZE_BYTES,
    LOADED_MODEL_VRAM_BYTES,
    RUNNING_MODELS,
    STATE_LAST_SUCCESS_TIMESTAMP,
    STATE_UP,
)


def _string(value: Any, fallback: str = "unknown") -> str:
    if value in (None, ""):
        return fallback
    return str(value)


def _number(value: Any) -> float:
    if value in (None, ""):
        return 0.0
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _expires_at_to_unix(value: Any) -> float:
    if not value:
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value)
    if text.endswith("Z"):
        text = text.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(text).timestamp()
    except ValueError:
        return 0.0


@dataclass(slots=True)
class LoadedModelSnapshot:
    model: str
    digest: str
    size_bytes: float
    vram_bytes: float
    expires_at: str | None


@dataclass(slots=True)
class InstalledModelSnapshot:
    model: str
    digest: str
    size_bytes: float
    family: str
    parameter_size: str
    quantization: str


@dataclass(slots=True)
class MonitorState:
    up: bool = False
    last_error: str | None = None
    last_poll_timestamp: float | None = None
    running_models: list[LoadedModelSnapshot] = field(default_factory=list)
    installed_models: list[InstalledModelSnapshot] = field(default_factory=list)

    def to_summary(self, grafana_url: str, prometheus_url: str, ollama_base_url: str) -> dict[str, Any]:
        return {
            "up": self.up,
            "last_error": self.last_error,
            "last_poll_timestamp": self.last_poll_timestamp,
            "ollama_base_url": ollama_base_url,
            "grafana_url": grafana_url,
            "prometheus_url": prometheus_url,
            "running_models_count": len(self.running_models),
            "installed_models_count": len(self.installed_models),
            "running_models": [asdict(model) for model in self.running_models],
            "installed_models": [asdict(model) for model in self.installed_models],
        }


class OllamaStatePoller:
    def __init__(self, client: httpx.AsyncClient, ollama_base_url: str) -> None:
        self._client = client
        self._ollama_base_url = ollama_base_url.rstrip("/")
        self.state = MonitorState()

    async def run_forever(self, interval_seconds: float) -> None:
        while True:
            await self.refresh_once()
            await asyncio.sleep(interval_seconds)

    async def refresh_once(self) -> None:
        poll_time = time.time()
        try:
            ps_response, tags_response = await asyncio.gather(
                self._client.get(f"{self._ollama_base_url}/api/ps"),
                self._client.get(f"{self._ollama_base_url}/api/tags"),
            )
            ps_response.raise_for_status()
            tags_response.raise_for_status()

            ps_payload = ps_response.json()
            tags_payload = tags_response.json()

            running_models = [
                LoadedModelSnapshot(
                    model=_string(item.get("model") or item.get("name")),
                    digest=_string(item.get("digest")),
                    size_bytes=_number(item.get("size")),
                    vram_bytes=_number(item.get("size_vram")),
                    expires_at=item.get("expires_at"),
                )
                for item in ps_payload.get("models", [])
            ]
            installed_models = [
                InstalledModelSnapshot(
                    model=_string(item.get("model") or item.get("name")),
                    digest=_string(item.get("digest")),
                    size_bytes=_number(item.get("size")),
                    family=_string(item.get("details", {}).get("family")),
                    parameter_size=_string(item.get("details", {}).get("parameter_size")),
                    quantization=_string(item.get("details", {}).get("quantization_level")),
                )
                for item in tags_payload.get("models", [])
            ]

            self.state.up = True
            self.state.last_error = None
            self.state.last_poll_timestamp = poll_time
            self.state.running_models = running_models
            self.state.installed_models = installed_models

            STATE_UP.set(1)
            STATE_LAST_SUCCESS_TIMESTAMP.set(poll_time)
            RUNNING_MODELS.set(len(running_models))
            INSTALLED_MODELS.set(len(installed_models))

            LOADED_MODEL.clear()
            LOADED_MODEL_VRAM_BYTES.clear()
            LOADED_MODEL_SIZE_BYTES.clear()
            LOADED_MODEL_EXPIRES_AT.clear()
            INSTALLED_MODEL_SIZE_BYTES.clear()

            for model in running_models:
                labels = {"model": model.model, "digest": model.digest}
                LOADED_MODEL.labels(**labels).set(1)
                LOADED_MODEL_VRAM_BYTES.labels(**labels).set(model.vram_bytes)
                LOADED_MODEL_SIZE_BYTES.labels(**labels).set(model.size_bytes)
                LOADED_MODEL_EXPIRES_AT.labels(**labels).set(_expires_at_to_unix(model.expires_at))

            for model in installed_models:
                INSTALLED_MODEL_SIZE_BYTES.labels(
                    model=model.model,
                    digest=model.digest,
                    family=model.family,
                    parameter_size=model.parameter_size,
                    quantization=model.quantization,
                ).set(model.size_bytes)

        except Exception as exc:
            self.state.up = False
            self.state.last_error = str(exc)
            self.state.last_poll_timestamp = poll_time
            self.state.running_models = []
            self.state.installed_models = []

            STATE_UP.set(0)
            RUNNING_MODELS.set(0)
            INSTALLED_MODELS.set(0)
            LOADED_MODEL.clear()
            LOADED_MODEL_VRAM_BYTES.clear()
            LOADED_MODEL_SIZE_BYTES.clear()
            LOADED_MODEL_EXPIRES_AT.clear()
            INSTALLED_MODEL_SIZE_BYTES.clear()

