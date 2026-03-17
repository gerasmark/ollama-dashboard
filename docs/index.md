# Ollama Dashboard

Ollama Dashboard is a self-hosted observability stack for Ollama. It combines:

- a lightweight FastAPI monitoring gateway
- node-exporter host telemetry
- optional NVIDIA dcgm-exporter telemetry
- Prometheus scraping and alert rules
- Grafana dashboards
- small playground tools for manual and scripted testing

The gateway sits in front of Ollama and gives you two kinds of visibility:

- state visibility from polling `/api/ps` and `/api/tags`
- request visibility from traffic routed through the gateway

## What This Repo Is For

Use this repo if you want to:

- inspect installed and loaded models
- monitor host CPU and memory
- monitor NVIDIA GPU utilization and memory when available
- monitor request rates and latency
- track prompt and completion token totals
- expose Ollama telemetry in Prometheus
- visualize local LLM usage in Grafana

## Main Components

- `ollama-monitor` on port `8080`
- `prometheus` on port `9090`
- `grafana` on port `3000`
- `node-exporter` on port `9100` inside the compose network
- `dcgm-exporter` on port `9400` inside the compose network when the `gpu` profile is enabled

## Grafana Login

- Username: `admin`
- Password: `admin`

## Runtime Modes

This repo ships two compose modes:

- `compose.yaml`
  Use this when Ollama is reachable from containers over the normal Docker bridge network.
- `compose.host-ollama.yaml`
  Use this when Ollama is bound only to `127.0.0.1:11434` on the host. This is the active mode for the current machine.

Both modes support an optional `gpu` compose profile for NVIDIA systems.

## Where To Start

- Read [Getting Started](getting-started.md) for startup commands.
- Read [Architecture](architecture.md) for the request and metrics flow.
- Read [Playground](playground.md) for curl and load-test examples.
