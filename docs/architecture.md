# Architecture

## High-Level Flow

The runtime path is:

`client -> ollama-monitor -> Ollama`

And the observability path is:

`ollama-monitor, node-exporter, dcgm-exporter -> Prometheus -> Grafana`

## Components

### Ollama Monitor

The monitor service is implemented in [`services/ollama-monitor/app/main.py`](../services/ollama-monitor/app/main.py).

It provides:

- `/`
  A lightweight operator page
- `/healthz`
  Health summary for the gateway and state poller
- `/metrics`
  Prometheus metrics endpoint
- `/api/monitor/summary`
  JSON summary of current monitored state
- `/api/*` and `/v1/*`
  Reverse-proxied Ollama API traffic

### State Polling

Background polling is implemented in [`services/ollama-monitor/app/state.py`](../services/ollama-monitor/app/state.py).

It periodically calls:

- `/api/ps`
- `/api/tags`

That gives the dashboard visibility into:

- whether Ollama is reachable
- how many models are installed
- how many models are currently loaded
- model size and VRAM usage

### System Exporters

Prometheus also scrapes system-level exporters:

- `node-exporter` for host CPU and memory telemetry
- `dcgm-exporter` for NVIDIA GPU telemetry when the optional `gpu` compose profile is enabled

### Request Instrumentation

Request instrumentation is handled in [`services/ollama-monitor/app/main.py`](../services/ollama-monitor/app/main.py) and [`services/ollama-monitor/app/proxy.py`](../services/ollama-monitor/app/proxy.py).

For every proxied request, the gateway records:

- inflight request count
- request totals by path, method, status code, and model
- request duration histograms

For native Ollama response payloads, it also extracts:

- prompt token count
- completion token count
- total generation duration
- load duration
- prompt evaluation duration
- output evaluation duration
- generation seconds per token
- generation tokens per second

## Important Constraint

Polling alone is not enough for full request observability.

If clients call Ollama directly, you still get model inventory metrics, but you do not get:

- per-request latency
- HTTP status distribution
- token totals from proxied responses
- gateway-side traffic metrics

To populate those panels, route inference traffic through `http://localhost:8080`.
