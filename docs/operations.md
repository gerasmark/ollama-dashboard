# Operations

## Common Health Checks

### Monitor Health

```bash
curl http://localhost:8080/healthz
```

### Monitor Summary

```bash
curl http://localhost:8080/api/monitor/summary
```

### Prometheus Targets

```bash
curl http://localhost:9090/api/v1/targets
```

Expected healthy targets:

- `prometheus`
- `ollama-monitor`
- `node-exporter`
- `dcgm-exporter` only when the `gpu` compose profile is enabled

If the `gpu` profile is not enabled, the `dcgm-exporter` target will show as down and the GPU panels will remain empty.

## Grafana

- URL: `http://localhost:3000`
- Username: `admin`
- Password: `admin`

## Troubleshooting

### Grafana Opens But Panels Fail

Check:

- Prometheus target health
- monitor `/metrics`
- Grafana logs

Useful commands:

```bash
docker compose -f compose.host-ollama.yaml ps
docker compose -f compose.host-ollama.yaml logs --tail=100 grafana
docker compose -f compose.host-ollama.yaml logs --tail=100 prometheus
curl http://localhost:9090/api/v1/targets
curl http://localhost:8080/metrics
```

### Monitor Shows Degraded

That means the gateway cannot reach the configured upstream Ollama API.

Check:

- the value of `OLLAMA_BASE_URL`
- whether Ollama is actually listening
- whether you should be using host-Ollama mode instead of bridge mode

### No Request Metrics In Grafana

This usually means clients are calling Ollama directly instead of the gateway.

Use:

```bash
curl http://localhost:8080/api/chat ...
```

Not:

```bash
curl http://127.0.0.1:11434/api/chat ...
```

### GPU Panels Show No Data

Check:

- whether you started compose with `--profile gpu`
- whether the NVIDIA Container Toolkit is installed and working
- whether `dcgm-exporter` is healthy in Prometheus targets
