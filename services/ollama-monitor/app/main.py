from __future__ import annotations

import asyncio
import time
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from app.metrics import (
    COMPLETION_TOKENS_TOTAL,
    EVAL_DURATION_SECONDS,
    GENERATION_SECONDS_PER_TOKEN,
    GENERATION_TOKENS_PER_SECOND,
    HTTP_REQUESTS_TOTAL,
    LOAD_DURATION_SECONDS,
    PROMPT_EVAL_DURATION_SECONDS,
    PROMPT_TOKENS_TOTAL,
    REQUEST_DURATION_SECONDS,
    REQUESTS_INFLIGHT,
    STREAM_ABORTS_TOTAL,
    TOTAL_DURATION_SECONDS,
)
from app.proxy import ResponseMetricsParser, extract_requested_model, forwarded_headers, status_class
from app.settings import Settings, load_settings
from app.state import OllamaStatePoller


SETTINGS = load_settings()
STATIC_DIR = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    timeout = httpx.Timeout(
        connect=10.0,
        read=SETTINGS.request_timeout_seconds,
        write=30.0,
        pool=30.0,
    )
    client = httpx.AsyncClient(timeout=timeout)
    poller = OllamaStatePoller(client=client, ollama_base_url=SETTINGS.ollama_base_url)
    app.state.client = client
    app.state.poller = poller
    app.state.settings = SETTINGS
    await poller.refresh_once()
    app.state.poller_task = asyncio.create_task(poller.run_forever(SETTINGS.scrape_interval_seconds))
    try:
        yield
    finally:
        app.state.poller_task.cancel()
        try:
            await app.state.poller_task
        except asyncio.CancelledError:
            pass
        await client.aclose()


app = FastAPI(title="Ollama Monitor", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
async def dashboard() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/healthz")
async def healthz(request: Request) -> JSONResponse:
    poller: OllamaStatePoller = request.app.state.poller
    status_code = 200 if poller.state.up else 503
    return JSONResponse(
        {
            "status": "ok" if poller.state.up else "degraded",
            "ollama_base_url": request.app.state.settings.ollama_base_url,
            "last_error": poller.state.last_error,
            "last_poll_timestamp": poller.state.last_poll_timestamp,
        },
        status_code=status_code,
    )


@app.get("/metrics")
async def metrics() -> Response:
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/api/monitor/summary")
async def summary(request: Request) -> JSONResponse:
    poller: OllamaStatePoller = request.app.state.poller
    settings: Settings = request.app.state.settings
    return JSONResponse(poller.state.to_summary(settings.grafana_url, settings.prometheus_url, settings.ollama_base_url))


@app.api_route("/api/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"])
@app.api_route("/v1/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"])
async def proxy(request: Request, path: str) -> Response:
    del path
    body = await request.body()
    requested_model = extract_requested_model(request.headers.get("content-type"), body)
    request_path = request.url.path
    inflight = REQUESTS_INFLIGHT.labels(path=request_path)
    inflight.inc()

    started_at = time.perf_counter()
    client: httpx.AsyncClient = request.app.state.client
    upstream_url = f"{request.app.state.settings.ollama_base_url}{request.url.path}"
    if request.url.query:
        upstream_url = f"{upstream_url}?{request.url.query}"

    try:
        upstream_response = await client.send(
            client.build_request(
                method=request.method,
                url=upstream_url,
                headers=forwarded_headers(list(request.headers.raw)),
                content=body,
            ),
            stream=True,
        )
    except httpx.HTTPError as exc:
        elapsed = time.perf_counter() - started_at
        REQUEST_DURATION_SECONDS.labels(path=request_path, method=request.method, model=requested_model).observe(elapsed)
        HTTP_REQUESTS_TOTAL.labels(
            path=request_path,
            method=request.method,
            status_code="502",
            status_class="5xx",
            model=requested_model,
        ).inc()
        inflight.dec()
        return JSONResponse(
            {"error": "Failed to reach upstream Ollama server.", "details": str(exc)},
            status_code=502,
        )

    parser = ResponseMetricsParser(
        requested_model=requested_model,
        max_captured_line_bytes=request.app.state.settings.max_captured_line_bytes,
    )

    async def body_stream():
        final_model = requested_model
        try:
            async for chunk in upstream_response.aiter_bytes():
                parser.push(chunk)
                yield chunk
            payload_metrics = parser.finalize()
            if payload_metrics:
                final_model = payload_metrics.model
                PROMPT_TOKENS_TOTAL.labels(model=payload_metrics.model).inc(payload_metrics.prompt_tokens)
                COMPLETION_TOKENS_TOTAL.labels(model=payload_metrics.model).inc(payload_metrics.completion_tokens)
                if payload_metrics.total_duration_seconds > 0:
                    TOTAL_DURATION_SECONDS.labels(path=request_path, model=payload_metrics.model).observe(payload_metrics.total_duration_seconds)
                if payload_metrics.load_duration_seconds > 0:
                    LOAD_DURATION_SECONDS.labels(model=payload_metrics.model).observe(payload_metrics.load_duration_seconds)
                if payload_metrics.prompt_eval_duration_seconds > 0:
                    PROMPT_EVAL_DURATION_SECONDS.labels(model=payload_metrics.model).observe(payload_metrics.prompt_eval_duration_seconds)
                if payload_metrics.eval_duration_seconds > 0:
                    EVAL_DURATION_SECONDS.labels(model=payload_metrics.model).observe(payload_metrics.eval_duration_seconds)
                if payload_metrics.eval_duration_seconds > 0 and payload_metrics.completion_tokens > 0:
                    seconds_per_token = payload_metrics.eval_duration_seconds / payload_metrics.completion_tokens
                    tokens_per_second = payload_metrics.completion_tokens / payload_metrics.eval_duration_seconds
                    GENERATION_SECONDS_PER_TOKEN.labels(model=payload_metrics.model).observe(seconds_per_token)
                    GENERATION_TOKENS_PER_SECOND.labels(model=payload_metrics.model).observe(tokens_per_second)
        except asyncio.CancelledError:
            STREAM_ABORTS_TOTAL.labels(path=request_path, model=final_model).inc()
            raise
        except Exception:
            STREAM_ABORTS_TOTAL.labels(path=request_path, model=final_model).inc()
            raise
        finally:
            elapsed = time.perf_counter() - started_at
            payload_metrics = parser.finalize()
            final_model = payload_metrics.model if payload_metrics else final_model
            REQUEST_DURATION_SECONDS.labels(path=request_path, method=request.method, model=final_model).observe(elapsed)
            HTTP_REQUESTS_TOTAL.labels(
                path=request_path,
                method=request.method,
                status_code=str(upstream_response.status_code),
                status_class=status_class(upstream_response.status_code),
                model=final_model,
            ).inc()
            inflight.dec()
            await upstream_response.aclose()

    headers = {
        key: value
        for key, value in upstream_response.headers.items()
        if key.lower() not in {"content-length", "connection", "content-encoding", "transfer-encoding", "content-type"}
    }
    return StreamingResponse(
        body_stream(),
        status_code=upstream_response.status_code,
        headers=headers,
        media_type=upstream_response.headers.get("content-type"),
    )
