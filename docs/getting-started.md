# Getting Started

## Prerequisites

- Docker and Docker Compose
- A running Ollama server
- Python 3 if you want to use the playground scripts locally
- NVIDIA Container Toolkit if you want GPU telemetry panels

## Configuration

The main environment knobs are:

- `OLLAMA_BASE_URL`
- `MONITOR_SCRAPE_INTERVAL_SECONDS`
- `MONITOR_REQUEST_TIMEOUT_SECONDS`
- `MONITOR_MAX_CAPTURED_LINE_BYTES`
- `GRAFANA_URL`
- `PROMETHEUS_URL`
- `NODE_EXPORTER_IMAGE`
- `DCGM_EXPORTER_IMAGE`

See [`.env.example`](../.env.example) for defaults.

## Start The Stack

### Default Bridge-Network Mode

```bash
docker compose up --build -d
```

### Default Bridge-Network Mode With GPU Telemetry

Use this on NVIDIA hosts when you want GPU panels in Grafana.

```bash
docker compose --profile gpu up --build -d
```

### Host-Ollama Mode

Use this when Ollama only listens on `127.0.0.1:11434` on the host.

```bash
docker compose -f compose.host-ollama.yaml up --build -d
```

### Host-Ollama Mode With GPU Telemetry

```bash
docker compose -f compose.host-ollama.yaml --profile gpu up --build -d
```

## Access The Services

- Monitor UI: `http://localhost:8080`
- Prometheus: `http://localhost:9090`
- Grafana: `http://localhost:3000`

## Useful Make Targets

```bash
make up
make up-gpu
make up-host-ollama
make up-host-ollama-gpu
make down
make down-host-ollama
make logs
make logs-host-ollama
make ps
make ps-host-ollama
```

## Build Or Serve The Docs

Install MkDocs first:

```bash
python3 -m pip install -r requirements-docs.txt
```

Then:

```bash
make docs-serve
```

Or:

```bash
make docs-build
```
