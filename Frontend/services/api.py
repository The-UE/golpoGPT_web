"""Sole HTTP client module for GolpoGPT 24M FastAPI backend."""

from __future__ import annotations

import json
import os
from collections.abc import Callable, Iterator
from typing import Any

import httpx

DEFAULT_BASE_URL = "http://localhost:8000"


class ApiError(Exception):
    """Structured plain-English API error raised on HTTP or network failures."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        detail: str | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.detail = detail


def _read_streamlit_secret(key: str) -> str | None:
    """Safely read a top-level key from st.secrets (e.g., Streamlit Community Cloud)."""
    try:
        import streamlit as st

        val = st.secrets.get(key)
        if val is not None:
            text = str(val).strip()
            return text or None
    except Exception:
        return None
    return None


def get_base_url() -> str:
    """Resolve backend base URL from env or st.secrets (API_URL -> BACKEND_URL -> localhost)."""
    raw = (
        os.getenv("API_URL")
        or os.getenv("BACKEND_URL")
        or _read_streamlit_secret("API_URL")
        or _read_streamlit_secret("BACKEND_URL")
        or DEFAULT_BASE_URL
    )
    return raw.strip().rstrip("/") or DEFAULT_BASE_URL


def _make_client(timeout: httpx.Timeout | float) -> httpx.Client:
    """Create an httpx.Client that bypasses local proxy vars and follows HTTPS redirects."""
    return httpx.Client(timeout=timeout, trust_env=False, follow_redirects=True)


def _format_detail(raw_detail: Any) -> str | None:
    """Turn FastAPI `detail` (string or Pydantic error list) into plain English."""
    if raw_detail is None:
        return None
    if isinstance(raw_detail, str):
        cleaned = raw_detail.strip()
        return cleaned or None
    if isinstance(raw_detail, list):
        parts: list[str] = []
        for item in raw_detail:
            if isinstance(item, dict):
                loc = item.get("loc") or []
                field_parts = [str(seg) for seg in loc if str(seg) not in ("body", "query", "path")]
                msg = str(item.get("msg") or "").strip()
                if field_parts and msg:
                    parts.append(f"{'.'.join(field_parts)}: {msg}")
                elif msg:
                    parts.append(msg)
            else:
                text = str(item).strip()
                if text:
                    parts.append(text)
        return "; ".join(parts) if parts else None
    return str(raw_detail).strip() or None


def _raise_for_response(response: httpx.Response) -> None:
    """Inspect a non-2xx httpx.Response and raise a plain-English ApiError."""
    status_code = response.status_code
    detail: str | None = None
    try:
        payload = response.json()
        if isinstance(payload, dict):
            detail = _format_detail(payload.get("detail"))
    except ValueError:
        text = response.text.strip()
        detail = text[:300] if text else None

    if status_code == 400:
        msg = detail or "Invalid generation input. Please check your prompt and try again."
    elif status_code == 422:
        msg = detail or "One or more request parameters are invalid or out of range."
    elif status_code == 503:
        msg = detail or "The GolpoGPT model is not loaded on the server yet."
    else:
        msg = detail or f"The server returned an unexpected error (HTTP {status_code})."

    raise ApiError(msg, status_code=status_code, detail=detail)


def _translate_request_error(exc: httpx.RequestError) -> ApiError:
    """Convert low-level httpx transport/timeout errors into a clear ApiError."""
    if isinstance(exc, httpx.TimeoutException):
        return ApiError(
            "The GolpoGPT server took too long to respond. Please try again.",
            status_code=None,
            detail=str(exc),
        )
    return ApiError(
        "Cannot reach the GolpoGPT backend server. Check that it is running and try again.",
        status_code=None,
        detail=str(exc),
    )


def get_health(
    *,
    base_url: str | None = None,
    client: httpx.Client | None = None,
) -> dict[str, Any]:
    """GET /health — server health and model load status."""
    url = f"{(base_url or get_base_url()).rstrip('/')}/health"
    owns_client = client is None
    http_client = client or _make_client(httpx.Timeout(connect=5.0, read=10.0, write=5.0, pool=5.0))
    try:
        response = http_client.get(url)
        if response.status_code >= 400:
            _raise_for_response(response)
        return response.json()
    except ApiError:
        raise
    except httpx.RequestError as exc:
        raise _translate_request_error(exc) from exc
    except ValueError as exc:
        raise ApiError("Received invalid JSON from /health.", detail=str(exc)) from exc
    finally:
        if owns_client:
            http_client.close()


def get_model_info(
    *,
    base_url: str | None = None,
    client: httpx.Client | None = None,
) -> dict[str, Any]:
    """GET /model/info — loaded model metadata and transformer hyperparameters."""
    url = f"{(base_url or get_base_url()).rstrip('/')}/model/info"
    owns_client = client is None
    http_client = client or _make_client(httpx.Timeout(connect=5.0, read=15.0, write=5.0, pool=5.0))
    try:
        response = http_client.get(url)
        if response.status_code >= 400:
            _raise_for_response(response)
        return response.json()
    except ApiError:
        raise
    except httpx.RequestError as exc:
        raise _translate_request_error(exc) from exc
    except ValueError as exc:
        raise ApiError("Received invalid JSON from /model/info.", detail=str(exc)) from exc
    finally:
        if owns_client:
            http_client.close()


def tokenize_text(
    text: str,
    *,
    base_url: str | None = None,
    client: httpx.Client | None = None,
) -> dict[str, Any]:
    """POST /tokenize — encode text with GolpoGPT's byte-level BPE tokenizer."""
    url = f"{(base_url or get_base_url()).rstrip('/')}/tokenize"
    owns_client = client is None
    http_client = client or _make_client(httpx.Timeout(connect=5.0, read=15.0, write=10.0, pool=5.0))
    try:
        response = http_client.post(url, json={"text": text})
        if response.status_code >= 400:
            _raise_for_response(response)
        return response.json()
    except ApiError:
        raise
    except httpx.RequestError as exc:
        raise _translate_request_error(exc) from exc
    except ValueError as exc:
        raise ApiError("Received invalid JSON from /tokenize.", detail=str(exc)) from exc
    finally:
        if owns_client:
            http_client.close()


def stop_generation(
    request_id: str,
    *,
    base_url: str | None = None,
    client: httpx.Client | None = None,
) -> dict[str, Any]:
    """POST /generate/stop/{request_id} — immediately halt an active generation stream."""
    url = f"{(base_url or get_base_url()).rstrip('/')}/generate/stop/{request_id}"
    owns_client = client is None
    http_client = client or _make_client(httpx.Timeout(connect=2.0, read=3.0, write=3.0, pool=3.0))
    try:
        response = http_client.post(url)
        if response.status_code >= 400:
            _raise_for_response(response)
        return response.json()
    except ApiError:
        raise
    except httpx.RequestError as exc:
        raise _translate_request_error(exc) from exc
    except ValueError as exc:
        raise ApiError("Received invalid JSON from /generate/stop.", detail=str(exc)) from exc
    finally:
        if owns_client:
            http_client.close()


def stop_generation_safe(request_id: str | None, *, base_url: str | None = None) -> bool:
    """Best-effort cancellation helper safe to call inside `finally:` blocks."""
    if not request_id:
        return False
    try:
        result = stop_generation(request_id, base_url=base_url)
        return bool(result.get("stopped", False))
    except Exception:
        return False


def build_generation_payload(
    *,
    mode: str,
    opening: str = "",
    topic: str = "",
    theme: str = "",
    style: str = "",
    settings: dict[str, Any],
) -> dict[str, Any]:
    """Construct a valid GenerationRequest body matching Backend's schema."""
    payload: dict[str, Any] = {
        "max_new_tokens": int(settings.get("max_new_tokens", 412)),
        "temperature": float(settings.get("temperature", 0.3)),
        "top_k": int(settings.get("top_k", 50)),
        "seed": settings.get("seed"),
        "stop_on_eos": bool(settings.get("stop_on_eos", True)),
        "return_token_probs": bool(settings.get("return_token_probs", True)),
    }

    clean_opening = opening.strip()
    if mode == "custom":
        clean_topic = topic.strip() or None
        clean_theme = theme.strip() or None
        clean_style = style.strip() or None
        payload["topic"] = clean_topic
        payload["theme"] = clean_theme
        payload["style"] = clean_style
        payload["story_start"] = clean_opening
    else:
        payload["story_start"] = clean_opening

    return payload


def stream_generate(
    payload: dict[str, Any],
    *,
    on_request_id: Callable[[str], None] | None = None,
    base_url: str | None = None,
    client: httpx.Client | None = None,
) -> Iterator[dict[str, Any]]:
    """POST /generate — stream parsed NDJSON events (`start`, `token`, `done`)."""
    url = f"{(base_url or get_base_url()).rstrip('/')}/generate"
    owns_client = client is None
    http_client = client or _make_client(httpx.Timeout(connect=10.0, read=180.0, write=10.0, pool=5.0))
    seen_request_id: str | None = None

    try:
        with http_client.stream("POST", url, json=payload) as response:
            header_req_id = response.headers.get("X-Request-Id") or response.headers.get("x-request-id")
            if header_req_id:
                seen_request_id = header_req_id
                if on_request_id is not None:
                    on_request_id(header_req_id)

            if response.status_code >= 400:
                response.read()
                _raise_for_response(response)

            for raw_line in response.iter_lines():
                line = raw_line.strip()
                if not line:
                    continue
                try:
                    event = json.loads(line)
                except ValueError as exc:
                    raise ApiError("Received malformed stream data from /generate.", detail=str(exc)) from exc

                if isinstance(event, dict):
                    evt_req_id = event.get("request_id")
                    if evt_req_id and evt_req_id != seen_request_id:
                        seen_request_id = str(evt_req_id)
                        if on_request_id is not None:
                            on_request_id(seen_request_id)
                    yield event
    except ApiError:
        raise
    except httpx.RequestError as exc:
        raise _translate_request_error(exc) from exc
    finally:
        if owns_client:
            http_client.close()


# ---- Streamlit-cached read helpers (safe to import in non-Streamlit unit tests) ----

try:
    import streamlit as st

    @st.cache_data(ttl=15, show_spinner=False)
    def fetch_health_cached(base_url: str) -> dict[str, Any]:
        """Cached GET /health status check for sidebar indicator."""
        try:
            return {"ok": True, "data": get_health(base_url=base_url), "error": None}
        except ApiError as exc:
            return {"ok": False, "data": None, "error": exc.message}

    @st.cache_data(ttl=300, show_spinner=False)
    def fetch_model_info_cached(base_url: str) -> dict[str, Any]:
        """Cached GET /model/info fetch for Model Explorer."""
        try:
            return {"ok": True, "data": get_model_info(base_url=base_url), "error": None}
        except ApiError as exc:
            return {"ok": False, "data": None, "error": exc.message}

    def clear_model_info_cache() -> None:
        fetch_model_info_cached.clear()

    def clear_health_cache() -> None:
        fetch_health_cached.clear()

except Exception:  # pragma: no cover - fallback when streamlit is unavailable
    def fetch_health_cached(base_url: str) -> dict[str, Any]:
        try:
            return {"ok": True, "data": get_health(base_url=base_url), "error": None}
        except ApiError as exc:
            return {"ok": False, "data": None, "error": exc.message}

    def fetch_model_info_cached(base_url: str) -> dict[str, Any]:
        try:
            return {"ok": True, "data": get_model_info(base_url=base_url), "error": None}
        except ApiError as exc:
            return {"ok": False, "data": None, "error": exc.message}

    def clear_model_info_cache() -> None:
        pass

    def clear_health_cache() -> None:
        pass
