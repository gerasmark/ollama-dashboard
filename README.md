# Ollama Dashboard

Ollama Dashboard is a self-hosted monitoring stack for local Ollama deployments. It gives you:

- a monitoring gateway that proxies Ollama API traffic and exports Prometheus metrics
- a lightweight operator page at `http://localhost:8080`
- Prometheus scraping and alert rules
- a provisioned Grafana dashboard for request, model, and host visibility

Project documentation is also available as an MkDocs site. See [mkdocs.yml](/home/user/Documents/ollama-dashboard/mkdocs.yml) and the [docs](/home/user/Documents/ollama-dashboard/docs) folder.

Default Grafana credentials are:

- username: `admin`
- password: `admin`

## What It Monitors

The custom `ollama-monitor` service does two jobs:

1. It polls Ollama state endpoints:
   - `/api/ps` for loaded models and VRAM usage
   - `/api/tags` for installed model inventory
2. It acts as a reverse proxy for inference traffic:
   - `/api/*`
   - `/v1/*`

Route your clients through the gateway instead of calling Ollama directly if you want request metrics.

The stack also includes:

- `node-exporter` for host CPU and memory telemetry
- optional `dcgm-exporter` for NVIDIA GPU telemetry when the `gpu` compose profile is enabled

## Metrics Included

- host CPU and memory telemetry
- optional NVIDIA GPU utilization and framebuffer telemetry
- Ollama reachability
- currently loaded model count
- installed model count
- loaded model VRAM and size
- loaded model expiry
- in-flight request count
- per-endpoint request count
- HTTP status code distribution
- per-model request latency
- request duration quantiles
- prompt token totals
- completion token totals
- average prompt and completion tokens per request
- generation speed histograms in seconds/token and tokens/second
- Ollama-reported load, prompt evaluation, evaluation, and total durations
- streaming abort count

Deep request payload metrics are currently strongest for Ollama native `/api/chat` and `/api/generate` responses because those endpoints expose final token and duration counters directly in their JSON payloads.

## Quick Start

1. Copy the environment file and adjust the Ollama address if needed:

   ```bash
   cp .env.example .env
   ```

2. Start the stack:

   ```bash
   docker compose up --build -d
   ```

   If you also want NVIDIA GPU panels and have the NVIDIA Container Toolkit installed:

   ```bash
   docker compose --profile gpu up --build -d
   ```

   If Ollama is running directly on the host and bound only to `127.0.0.1:11434`, use the host-Ollama mode instead:

   ```bash
   docker compose -f compose.host-ollama.yaml up --build -d
   ```

   Host-Ollama mode also supports the optional GPU profile:

   ```bash
   docker compose -f compose.host-ollama.yaml --profile gpu up --build -d
   ```

3. Open:
   - dashboard: `http://localhost:8080`
   - grafana: `http://localhost:3000`
   - prometheus: `http://localhost:9090`

4. Send inference traffic through the gateway:

   ```bash
   curl http://localhost:8080/api/chat \
     -H 'Content-Type: application/json' \
     -d '{
       "model": "llama3.2",
       "messages": [{"role": "user", "content": "Explain why observability matters."}],
       "stream": false
     }'
   ```

## Configuration

Environment variables are defined in [.env.example](/home/user/Documents/ollama-dashboard/.env.example).

- `OLLAMA_BASE_URL`: upstream Ollama base URL
- `MONITOR_SCRAPE_INTERVAL_SECONDS`: state polling interval
- `MONITOR_REQUEST_TIMEOUT_SECONDS`: maximum upstream request time
- `MONITOR_MAX_CAPTURED_LINE_BYTES`: limit for buffered response parsing
- `GRAFANA_URL`: link used by the landing page
- `PROMETHEUS_URL`: link used by the landing page
- `NODE_EXPORTER_IMAGE`: node-exporter image override
- `DCGM_EXPORTER_IMAGE`: NVIDIA dcgm-exporter image override

## Project Layout

- [compose.yaml](/home/user/Documents/ollama-dashboard/compose.yaml)
- [compose.host-ollama.yaml](/home/user/Documents/ollama-dashboard/compose.host-ollama.yaml)
- [services/ollama-monitor/app/main.py](/home/user/Documents/ollama-dashboard/services/ollama-monitor/app/main.py)
- [infra/prometheus/prometheus.yml](/home/user/Documents/ollama-dashboard/infra/prometheus/prometheus.yml)
- [infra/prometheus/prometheus.host-ollama.yml](/home/user/Documents/ollama-dashboard/infra/prometheus/prometheus.host-ollama.yml)
- [infra/grafana/dashboards/ollama-overview.json](/home/user/Documents/ollama-dashboard/infra/grafana/dashboards/ollama-overview.json)

## Notes

- On Linux, `host.docker.internal` is wired through `host-gateway` in the compose service so the monitor container can reach a host-running Ollama instance.
- If Ollama is bound to `127.0.0.1:11434` only, the default bridge-network stack cannot reach it. Use [compose.host-ollama.yaml](/home/user/Documents/ollama-dashboard/compose.host-ollama.yaml) in that case.
- If your clients keep calling Ollama directly, you will still get model inventory metrics from polling, but you will not get gateway request metrics.
- `/v1/*` traffic is proxied, but token and duration extraction depends on the upstream response format. Native Ollama `/api/*` endpoints provide the richest telemetry.
- GPU panels require the `gpu` compose profile and a working NVIDIA Container Toolkit setup. Without that profile, GPU panels will show no data.
