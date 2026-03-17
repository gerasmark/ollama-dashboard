# Metrics And Dashboards

## Prometheus Metrics

Metric definitions live in [`services/ollama-monitor/app/metrics.py`](../services/ollama-monitor/app/metrics.py).

## Main Metric Groups

### Gateway Metrics

- `ollama_gateway_requests_inflight`
- `ollama_gateway_http_requests_total`
- `ollama_gateway_request_duration_seconds`
- `ollama_gateway_total_duration_seconds`
- `ollama_gateway_load_duration_seconds`
- `ollama_gateway_prompt_eval_duration_seconds`
- `ollama_gateway_eval_duration_seconds`
- `ollama_gateway_generation_seconds_per_token`
- `ollama_gateway_generation_tokens_per_second`
- `ollama_gateway_prompt_tokens_total`
- `ollama_gateway_completion_tokens_total`
- `ollama_gateway_stream_aborts_total`

### State Metrics

- `ollama_state_up`
- `ollama_state_last_success_timestamp_seconds`
- `ollama_running_models`
- `ollama_installed_models`
- `ollama_state_model_loaded`
- `ollama_state_model_vram_bytes`
- `ollama_state_model_size_bytes`
- `ollama_state_model_expires_at_unixtime`
- `ollama_state_installed_model_size_bytes`

### System Exporter Metrics

The stack also scrapes:

- `node-exporter` for host CPU and memory metrics
- `dcgm-exporter` for NVIDIA GPU metrics when the `gpu` compose profile is enabled

## Grafana

Grafana is provisioned automatically from:

- [`infra/grafana/provisioning/datasources/prometheus.yml`](../infra/grafana/provisioning/datasources/prometheus.yml)
- [`infra/grafana/provisioning/dashboards/dashboards.yml`](../infra/grafana/provisioning/dashboards/dashboards.yml)
- [`infra/grafana/dashboards/ollama-overview.json`](../infra/grafana/dashboards/ollama-overview.json)

The provisioned dashboard now includes panels for:

- Ollama health, active requests, request rate, and 5xx ratio
- host CPU and memory usage
- optional NVIDIA GPU utilization and memory usage
- request rate by endpoint and HTTP response code breakdown
- p95 request latency by model
- request duration quantiles
- average token generation time by model
- p95 generation throughput by model
- completion throughput by model
- average prompt and generation tokens per request
- load events and stream aborts by model
- loaded model VRAM, size, and expiry
- installed model inventory including family, parameter size, and quantization

## Alerts

Prometheus alert rules live in [`infra/prometheus/alerts.yml`](../infra/prometheus/alerts.yml).

Current starter alerts include:

- Ollama unavailable
- high 5xx request ratio
- high p95 latency on chat/generate requests
