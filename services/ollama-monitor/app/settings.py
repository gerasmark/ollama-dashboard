from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(slots=True)
class Settings:
    ollama_base_url: str
    scrape_interval_seconds: float
    request_timeout_seconds: float
    max_captured_line_bytes: int
    grafana_url: str
    prometheus_url: str


def load_settings() -> Settings:
    return Settings(
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://host.docker.internal:11434").rstrip("/"),
        scrape_interval_seconds=float(os.getenv("MONITOR_SCRAPE_INTERVAL_SECONDS", "15")),
        request_timeout_seconds=float(os.getenv("MONITOR_REQUEST_TIMEOUT_SECONDS", "900")),
        max_captured_line_bytes=int(os.getenv("MONITOR_MAX_CAPTURED_LINE_BYTES", "262144")),
        grafana_url=os.getenv("GRAFANA_URL", "http://localhost:3000"),
        prometheus_url=os.getenv("PROMETHEUS_URL", "http://localhost:9090"),
    )

