from __future__ import annotations

from prometheus_client import Counter, Gauge, Histogram

REQUESTS_INFLIGHT = Gauge(
    "ollama_gateway_requests_inflight",
    "Number of in-flight requests handled by the Ollama monitoring gateway.",
    labelnames=("path",),
)

HTTP_REQUESTS_TOTAL = Counter(
    "ollama_gateway_http_requests_total",
    "Total number of requests proxied to Ollama.",
    labelnames=("path", "method", "status_code", "status_class", "model"),
)

REQUEST_DURATION_SECONDS = Histogram(
    "ollama_gateway_request_duration_seconds",
    "End-to-end duration of proxied Ollama requests.",
    labelnames=("path", "method", "model"),
    buckets=(0.1, 0.25, 0.5, 1, 2.5, 5, 10, 20, 30, 60, 120, 300, 600, 1200),
)

TOTAL_DURATION_SECONDS = Histogram(
    "ollama_gateway_total_duration_seconds",
    "Ollama-reported total generation duration from final response payloads.",
    labelnames=("path", "model"),
    buckets=(0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10, 20, 30, 60, 120, 300, 600),
)

LOAD_DURATION_SECONDS = Histogram(
    "ollama_gateway_load_duration_seconds",
    "Ollama-reported model load duration from final response payloads.",
    labelnames=("model",),
    buckets=(0.001, 0.01, 0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10, 20, 60),
)

PROMPT_EVAL_DURATION_SECONDS = Histogram(
    "ollama_gateway_prompt_eval_duration_seconds",
    "Ollama-reported prompt evaluation duration from final response payloads.",
    labelnames=("model",),
    buckets=(0.001, 0.01, 0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10, 20, 60, 120),
)

EVAL_DURATION_SECONDS = Histogram(
    "ollama_gateway_eval_duration_seconds",
    "Ollama-reported output token evaluation duration from final response payloads.",
    labelnames=("model",),
    buckets=(0.001, 0.01, 0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10, 20, 60, 120, 300, 600),
)

GENERATION_SECONDS_PER_TOKEN = Histogram(
    "ollama_gateway_generation_seconds_per_token",
    "Observed output-token generation time per completed Ollama response.",
    labelnames=("model",),
    buckets=(0.001, 0.0025, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2),
)

GENERATION_TOKENS_PER_SECOND = Histogram(
    "ollama_gateway_generation_tokens_per_second",
    "Observed output-token generation throughput per completed Ollama response.",
    labelnames=("model",),
    buckets=(0.5, 1, 2, 4, 8, 16, 32, 64, 96, 128, 192, 256, 384, 512, 768, 1024),
)

PROMPT_TOKENS_TOTAL = Counter(
    "ollama_gateway_prompt_tokens_total",
    "Prompt tokens reported by Ollama.",
    labelnames=("model",),
)

COMPLETION_TOKENS_TOTAL = Counter(
    "ollama_gateway_completion_tokens_total",
    "Completion tokens reported by Ollama.",
    labelnames=("model",),
)

STREAM_ABORTS_TOTAL = Counter(
    "ollama_gateway_stream_aborts_total",
    "Number of proxied streaming responses aborted before completion.",
    labelnames=("path", "model"),
)

STATE_UP = Gauge(
    "ollama_state_up",
    "Whether the monitor can successfully reach the configured Ollama API.",
)

STATE_LAST_SUCCESS_TIMESTAMP = Gauge(
    "ollama_state_last_success_timestamp_seconds",
    "Unix timestamp of the most recent successful Ollama state poll.",
)

RUNNING_MODELS = Gauge(
    "ollama_running_models",
    "Number of currently loaded models reported by /api/ps.",
)

INSTALLED_MODELS = Gauge(
    "ollama_installed_models",
    "Number of installed models reported by /api/tags.",
)

LOADED_MODEL = Gauge(
    "ollama_state_model_loaded",
    "Whether a model is currently loaded according to /api/ps.",
    labelnames=("model", "digest"),
)

LOADED_MODEL_VRAM_BYTES = Gauge(
    "ollama_state_model_vram_bytes",
    "VRAM bytes currently reserved by a loaded model.",
    labelnames=("model", "digest"),
)

LOADED_MODEL_SIZE_BYTES = Gauge(
    "ollama_state_model_size_bytes",
    "Model size in bytes for loaded models.",
    labelnames=("model", "digest"),
)

LOADED_MODEL_EXPIRES_AT = Gauge(
    "ollama_state_model_expires_at_unixtime",
    "Expiry timestamp for loaded models if provided by Ollama.",
    labelnames=("model", "digest"),
)

INSTALLED_MODEL_SIZE_BYTES = Gauge(
    "ollama_state_installed_model_size_bytes",
    "Size in bytes of installed models.",
    labelnames=("model", "digest", "family", "parameter_size", "quantization"),
)
