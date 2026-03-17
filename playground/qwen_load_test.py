#!/usr/bin/env python3
from __future__ import annotations

import argparse
import concurrent.futures
import json
import statistics
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


PROMPTS = [
    "Explain in two short paragraphs why observability matters for local LLM systems.",
    "Give three practical ways to reduce latency when serving a small model on consumer hardware.",
    "Summarize the tradeoff between quantization quality and memory usage in plain language.",
    "List five dashboard metrics that are useful for monitoring model inference performance.",
    "Describe the difference between request latency and token generation throughput.",
]


@dataclass(slots=True)
class RequestResult:
    index: int
    ok: bool
    status_code: int | None
    duration_seconds: float
    model: str
    prompt_tokens: int
    completion_tokens: int
    error: str | None = None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate test traffic against the Ollama monitor gateway.",
    )
    parser.add_argument(
        "--base-url",
        default="http://localhost:8080",
        help="Base URL for the Ollama monitor gateway.",
    )
    parser.add_argument(
        "--model",
        default="qwen3.5:0.8b",
        help="Model name to hit.",
    )
    parser.add_argument(
        "--count",
        type=int,
        default=20,
        help="Total number of requests to send.",
    )
    parser.add_argument(
        "--concurrency",
        type=int,
        default=4,
        help="Maximum number of concurrent requests.",
    )
    parser.add_argument(
        "--timeout-seconds",
        type=float,
        default=120.0,
        help="HTTP timeout for each request.",
    )
    parser.add_argument(
        "--stream",
        action="store_true",
        help="Enable streaming responses to exercise the streaming path.",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=0.2,
        help="Sampling temperature sent to Ollama.",
    )
    parser.add_argument(
        "--repeat-prompts",
        action="store_true",
        help="Reuse prompts as-is instead of appending a request id.",
    )
    return parser.parse_args()


def build_payload(model: str, prompt: str, stream: bool, temperature: float) -> dict[str, Any]:
    return {
        "model": model,
        "stream": stream,
        "messages": [
            {"role": "system", "content": "You answer briefly and directly."},
            {"role": "user", "content": prompt},
        ],
        "options": {
            "temperature": temperature,
        },
    }


def extract_last_json_object(raw_body: bytes) -> dict[str, Any] | None:
    if not raw_body:
        return None

    text = raw_body.decode("utf-8", errors="ignore").strip()
    if not text:
        return None

    for line in reversed(text.splitlines()):
        line = line.strip()
        if not line or not line.startswith("{"):
            continue
        try:
            payload = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(payload, dict):
            return payload
    return None


def perform_request(
    index: int,
    base_url: str,
    model: str,
    timeout_seconds: float,
    stream: bool,
    temperature: float,
    repeat_prompts: bool,
) -> RequestResult:
    prompt = PROMPTS[index % len(PROMPTS)]
    if not repeat_prompts:
        prompt = f"{prompt}\n\nRequest id: {index}"

    payload = build_payload(model=model, prompt=prompt, stream=stream, temperature=temperature)
    request = urllib.request.Request(
        url=f"{base_url.rstrip('/')}/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    started_at = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=timeout_seconds) as response:
            body = response.read()
            duration_seconds = time.perf_counter() - started_at
            response_payload = extract_last_json_object(body) or {}
            return RequestResult(
                index=index,
                ok=200 <= response.status < 300,
                status_code=response.status,
                duration_seconds=duration_seconds,
                model=str(response_payload.get("model") or model),
                prompt_tokens=int(response_payload.get("prompt_eval_count") or 0),
                completion_tokens=int(response_payload.get("eval_count") or 0),
            )
    except urllib.error.HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="ignore").strip()
        duration_seconds = time.perf_counter() - started_at
        return RequestResult(
            index=index,
            ok=False,
            status_code=exc.code,
            duration_seconds=duration_seconds,
            model=model,
            prompt_tokens=0,
            completion_tokens=0,
            error=error_body or str(exc),
        )
    except Exception as exc:  # pragma: no cover - defensive runtime wrapper
        duration_seconds = time.perf_counter() - started_at
        return RequestResult(
            index=index,
            ok=False,
            status_code=None,
            duration_seconds=duration_seconds,
            model=model,
            prompt_tokens=0,
            completion_tokens=0,
            error=str(exc),
        )


def print_result(result: RequestResult, total: int) -> None:
    status_code = result.status_code if result.status_code is not None else "n/a"
    latency = f"{result.duration_seconds:.2f}s"
    if result.ok:
        print(
            f"[{result.index + 1:03d}/{total:03d}] ok "
            f"status={status_code} latency={latency} "
            f"prompt_tokens={result.prompt_tokens} completion_tokens={result.completion_tokens}",
            flush=True,
        )
        return

    print(
        f"[{result.index + 1:03d}/{total:03d}] fail "
        f"status={status_code} latency={latency} error={result.error}",
        flush=True,
    )


def print_summary(results: list[RequestResult], wall_time_seconds: float) -> None:
    successes = [result for result in results if result.ok]
    failures = [result for result in results if not result.ok]
    latencies = [result.duration_seconds for result in successes]
    prompt_tokens = sum(result.prompt_tokens for result in successes)
    completion_tokens = sum(result.completion_tokens for result in successes)

    print()
    print("Summary")
    print(f"  requests: {len(results)}")
    print(f"  success: {len(successes)}")
    print(f"  failed: {len(failures)}")
    print(f"  wall_time_seconds: {wall_time_seconds:.2f}")
    print(f"  achieved_rps: {len(results) / wall_time_seconds:.2f}" if wall_time_seconds > 0 else "  achieved_rps: n/a")
    print(f"  prompt_tokens: {prompt_tokens}")
    print(f"  completion_tokens: {completion_tokens}")
    if latencies:
        print(f"  avg_latency_seconds: {statistics.mean(latencies):.2f}")
        print(f"  p50_latency_seconds: {statistics.median(latencies):.2f}")
        print(f"  max_latency_seconds: {max(latencies):.2f}")


def main() -> int:
    args = parse_args()

    if args.count <= 0:
        print("--count must be greater than 0", file=sys.stderr)
        return 2
    if args.concurrency <= 0:
        print("--concurrency must be greater than 0", file=sys.stderr)
        return 2

    worker_count = min(args.concurrency, args.count)
    print(
        f"Sending {args.count} request(s) to {args.base_url.rstrip('/')}/api/chat "
        f"with model={args.model} concurrency={worker_count} stream={args.stream}",
        flush=True,
    )

    started_at = time.perf_counter()
    results: list[RequestResult] = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=worker_count) as executor:
        future_to_index = {
            executor.submit(
                perform_request,
                index,
                args.base_url,
                args.model,
                args.timeout_seconds,
                args.stream,
                args.temperature,
                args.repeat_prompts,
            ): index
            for index in range(args.count)
        }

        for future in concurrent.futures.as_completed(future_to_index):
            result = future.result()
            results.append(result)
            print_result(result, args.count)

    wall_time_seconds = time.perf_counter() - started_at
    results.sort(key=lambda item: item.index)
    print_summary(results, wall_time_seconds)
    return 1 if any(not result.ok for result in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
