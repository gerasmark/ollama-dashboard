# Playground

The repo includes a small `playground/` area for manual and scripted testing.

## Files

- [`playground/curl-test.md`](../playground/curl-test.md)
- [`playground/qwen_load_test.py`](../playground/qwen_load_test.py)

## Manual Curl Test Through The Monitor

```bash
curl http://localhost:8080/api/chat \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "qwen3.5:0.8b",
    "stream": false,
    "messages": [
      {
        "role": "user",
        "content": "Say hello in one short sentence."
      }
    ]
  }'
```

## Direct Curl Test To Ollama

```bash
curl http://127.0.0.1:11434/api/chat \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "qwen3.5:0.8b",
    "stream": false,
    "messages": [
      {
        "role": "user",
        "content": "Say hello in one short sentence."
      }
    ]
  }'
```

## Load Test Script

The load script targets the monitor gateway by default, so it is useful for generating Grafana and Prometheus traffic.

Example:

```bash
python3 playground/qwen_load_test.py --count 25 --concurrency 5
```

Streaming example:

```bash
python3 playground/qwen_load_test.py --count 10 --concurrency 2 --stream
```

## Notes

- The script defaults to `qwen3.5:0.8b`
- The script defaults to `http://localhost:8080`
- If you bypass the monitor, the load will not appear in gateway request metrics

