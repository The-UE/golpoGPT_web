import asyncio
import json
import threading
import uuid
from collections.abc import AsyncIterator, Callable, Iterator
from typing import Any

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import StreamingResponse

from app.schemas.generation_schema import (
    GenerationRequest,
    StopGenerationResponse,
    StreamDoneEvent,
    StreamStartEvent,
    StreamTokenEvent,
)
from app.services.generation_service import generation_service

router = APIRouter(tags=["Generation"])

_STREAM_END = object()


def _next_or_end(gen: Iterator[dict[str, Any]]) -> Any:  # pull next event from sync generator across threads
    return next(gen, _STREAM_END)


def _validate_stream_event(event: dict[str, Any]) -> dict[str, Any]:  # validate outgoing NDJSON event against Pydantic schema
    event_type = event.get("type")
    if event_type == "start":
        return StreamStartEvent(**event).model_dump()
    if event_type == "token":
        return StreamTokenEvent(**event).model_dump()
    if event_type == "done":
        return StreamDoneEvent(**event).model_dump()
    return event


async def ndjson_stream_from_sync(http_request: Request, stop_event: threading.Event,
                                  sync_gen: Iterator[dict[str, Any]],
                                  on_event: Callable[[dict[str, Any]], None] | None = None,
                                  on_finish: Callable[[], None] | None = None) -> AsyncIterator[str]:  # async NDJSON bridge with instant disconnect stop
    try:
        while True:
            if await http_request.is_disconnected():
                stop_event.set()
                break

            event = await asyncio.to_thread(_next_or_end, sync_gen)
            if event is _STREAM_END:
                break

            validated = _validate_stream_event(event)
            if on_event is not None:
                on_event(validated)

            yield json.dumps(validated, ensure_ascii=False) + "\n"
    except asyncio.CancelledError:
        stop_event.set()
        raise
    finally:
        stop_event.set()  # immediately halts PyTorch loop on disconnect/error
        sync_gen.close()
        if on_finish is not None:
            on_finish()


@router.post("/generate")
async def generate_story(request: GenerationRequest, http_request: Request) -> StreamingResponse:  # POST /generate (NDJSON token stream + instant stop)
    request_id = uuid.uuid4().hex
    stop_event = threading.Event()

    sync_gen = generation_service.stream_story(
        prompt=request.prompt, topic=request.topic, theme=request.theme, style=request.style,
        story_start=request.story_start, max_new_tokens=request.max_new_tokens,
        temperature=request.temperature, top_k=request.top_k, seed=request.seed,
        stop_on_eos=request.stop_on_eos, return_token_probs=request.return_token_probs,
        stop_event=stop_event, request_id=request_id,
    )

    try:
        first_event = await asyncio.to_thread(_next_or_end, sync_gen)
    except RuntimeError as exc:
        sync_gen.close()
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except ValueError as exc:
        sync_gen.close()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    async def body() -> AsyncIterator[str]:
        if first_event is not _STREAM_END:
            yield json.dumps(_validate_stream_event(first_event), ensure_ascii=False) + "\n"
        async for line in ndjson_stream_from_sync(http_request, stop_event, sync_gen):
            yield line

    return StreamingResponse(body(), media_type="application/x-ndjson", headers={"X-Request-Id": request_id})


@router.post("/generate/stop/{request_id}", response_model=StopGenerationResponse)
def stop_generation(request_id: str) -> StopGenerationResponse:  # POST /generate/stop/{request_id} (explicit immediate stop)
    stopped = generation_service.stop_generation(request_id)
    return StopGenerationResponse(request_id=request_id, stopped=stopped)
