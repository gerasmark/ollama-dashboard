# Curl Test Commands

## Monitor Health

```bash
curl http://localhost:8080/healthz
```

## Qwen Chat Request Through Monitor Gateway

Use this if you want the request to show up in Prometheus and Grafana.

```bash
curl http://localhost:8080/api/chat \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "qwen3.5:0.8b",
    "stream": true,
    "messages": [
      {
        "role": "user",
        "content": "Say hello in one short sentence."
      }
    ]
  }'
```

## Qwen Chat Request Direct To Ollama

Use this only if you want to test Ollama itself without going through the monitor.

```bash
curl http://127.0.0.1:11434/api/chat \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "minimax-m2.5:cloud",
    "stream": true,
    "messages": [
      {
        "role": "user",
        "content": "Say hello in one short sentence."
      }
    ]
  }'
```
