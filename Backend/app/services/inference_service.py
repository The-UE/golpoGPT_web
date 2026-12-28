import threading
from collections.abc import Iterator
from typing import Any, Optional

from app.core.logging_config import get_logger
from app.services.model_loader_service import ModelLoader, model_loader

logger = get_logger(__name__)


def _serialize_token_step(entry: dict[str, Any]) -> dict[str, Any]:  # convert one token_log step's tensors to JSON-safe Python types
    tnsr_selected_prob = entry["selected_token_probability"]
    tnsr_top_k_probs = entry["top_k_probabilities"]
    return {
        "step": int(entry["step"]),
        "context_text": entry["context_text"],
        "selected_token_id": int(entry["selected_token_id"]),
        "selected_token_text": str(entry["selected_token_text"]),
        "selected_token_probability": float(
            tnsr_selected_prob.item() if hasattr(tnsr_selected_prob, "item") else tnsr_selected_prob
        ),
        "selected_token_rank": int(entry["selected_token_rank"]),
        "top_k_token_ids": [int(tok_id) for tok_id in entry["top_k_token_ids"]],
        "top_k_token_texts": list(entry["top_k_token_texts"]),
        "top_k_probabilities": [
            float(p)
            for p in (tnsr_top_k_probs.tolist() if hasattr(tnsr_top_k_probs, "tolist") else tnsr_top_k_probs)
        ],
    }


class InferenceService:

    def __init__(self, loader: ModelLoader = model_loader) -> None:
        self._loader = loader
        self._lock = threading.Lock()
        self._active_stops: dict[str, threading.Event] = {}  # request_id -> stop_event for immediate cancellation
        self._stops_lock = threading.Lock()

    def register_stop_event(self, request_id: str, stop_event: Optional[threading.Event] = None) -> threading.Event:  # track active stream
        event = stop_event or threading.Event()
        with self._stops_lock:
            self._active_stops[request_id] = event
        return event

    def trigger_stop(self, request_id: str) -> bool:  # signal an active stream to stop on the next token
        with self._stops_lock:
            event = self._active_stops.get(request_id)
        if event is None:
            return False
        event.set()
        return True

    def unregister_stop_event(self, request_id: str) -> None:  # clean up finished stream entry
        with self._stops_lock:
            self._active_stops.pop(request_id, None)

    def build_prompt(self, topic: Optional[str] = None, theme: Optional[str] = None,
                     style: Optional[str] = None, story_start: str = "") -> str:  # format prompt for GolpoGPT
        engine = self._loader.get_engine()
        return engine.build_prompt(topic=topic, theme=theme, style=style, story_start=story_start)

    def count_tokens(self, text: str) -> int:  # return BPE token count
        engine = self._loader.get_engine()
        return len(engine.tokenizer.encode(text))

    def tokenize_text(self, text: str) -> dict[str, Any]:  # break text into BPE token metadata for inspector UI
        engine = self._loader.get_engine()
        tokenizer = engine.tokenizer
        token_ids = tokenizer.encode(text) if text else []
        special_ids = set(tokenizer.special_to_id.values())

        tokens: list[dict[str, Any]] = []
        for idx, tid in enumerate(token_ids):
            raw_bytes = tokenizer.vocab[tid]
            tokens.append({
                "index": idx,
                "token_id": int(tid),
                "text": raw_bytes.decode("utf-8", errors="replace"),
                "byte_hex": raw_bytes.hex(),
                "byte_length": len(raw_bytes),
                "is_special": tid in special_ids,
            })

        decoded_text = tokenizer.decode(token_ids) if token_ids else ""
        return {
            "text": text,
            "decoded_text": decoded_text,
            "token_count": len(tokens),
            "char_count": len(text),
            "byte_count": len(text.encode("utf-8")),
            "vocab_size": int(engine.vocab_size),
            "tokens": tokens,
        }

    def generate_stream(self, prompt: str, max_new_tokens: int, temperature: float, top_k: Optional[int],
                        seed: Optional[int] = None, stop_on_eos: bool = True, return_token_probs: bool = False,
                        stop_event: Optional[threading.Event] = None) -> Iterator[dict[str, Any]]:  # yield 1 JSON-safe token dict per step
        engine = self._loader.get_engine()

        with self._lock:
            for item in engine.generate_text_stream(
                prompt=prompt, max_new_tokens=max_new_tokens, temperature=temperature,
                top_k=top_k, seed=seed, stop_on_eos=stop_on_eos,
                return_token_probs=return_token_probs, stop_event=stop_event,
            ):
                serialized_prob = _serialize_token_step(item["token_prob"]) if item["token_prob"] is not None else None
                yield {
                    "token_text": item["token_text"],
                    "is_eos": item["is_eos"],
                    "token_prob": serialized_prob,
                }


inference_service = InferenceService()
