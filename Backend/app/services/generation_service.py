import threading
import time
import uuid
from collections.abc import Iterator
from typing import Any, Optional

from app.core.config import settings
from app.core.logging_config import get_logger
from app.services.inference_service import InferenceService, inference_service

logger = get_logger(__name__)


class GenerationService:

    def __init__(self, inference: InferenceService = inference_service) -> None:
        self._inference = inference

    def stream_story(self, prompt: Optional[str] = None, topic: Optional[str] = None, theme: Optional[str] = None,
                     style: Optional[str] = None, story_start: str = "", max_new_tokens: Optional[int] = None,
                     temperature: Optional[float] = None, top_k: Optional[int] = None, seed: Optional[int] = None,
                     stop_on_eos: bool = True, return_token_probs: bool = False,
                     stop_event: Optional[threading.Event] = None,
                     request_id: Optional[str] = None) -> Iterator[dict[str, Any]]:  # stream start/token/done events with immediate stop
        resolved_max_new_tokens = min(
            settings.DEFAULT_MAX_NEW_TOKENS if max_new_tokens is None else max_new_tokens,
            settings.MAX_NEW_TOKENS_LIMIT,
        )
        resolved_temperature = settings.DEFAULT_TEMPERATURE if temperature is None else temperature
        resolved_top_k = settings.DEFAULT_TOP_K if top_k is None else top_k

        if prompt is not None:
            final_prompt = prompt.strip()
            if not final_prompt:
                raise ValueError("Prompt cannot be empty.")
        else:
            final_prompt = self._inference.build_prompt(topic=topic, theme=theme, style=style, story_start=story_start)

        prompt_tokens = self._inference.count_tokens(final_prompt)
        req_id = request_id or uuid.uuid4().hex
        active_stop = self._inference.register_stop_event(req_id, stop_event=stop_event)

        params = {
            "max_new_tokens": resolved_max_new_tokens,
            "temperature": resolved_temperature,
            "top_k": resolved_top_k,
            "seed": seed,
            "stop_on_eos": stop_on_eos,
            "return_token_probs": return_token_probs,
        }

        yield {"type": "start", "request_id": req_id, "prompt": final_prompt, "prompt_tokens": prompt_tokens, "parameters": params}

        chunks: list[str] = []
        collected_probs: list[dict[str, Any]] = []
        generated_tokens = 0
        start_time = time.perf_counter()

        try:
            for item in self._inference.generate_stream(
                prompt=final_prompt, max_new_tokens=resolved_max_new_tokens,
                temperature=resolved_temperature, top_k=resolved_top_k,
                seed=seed, stop_on_eos=stop_on_eos,
                return_token_probs=return_token_probs, stop_event=active_stop,
            ):
                token_text = item["token_text"]
                token_prob = item["token_prob"]
                if token_text:
                    chunks.append(token_text)
                if token_prob is not None:
                    collected_probs.append(token_prob)
                if not item["is_eos"] or token_prob is not None:
                    generated_tokens += 1

                yield {"type": "token", "text": token_text, "is_eos": item["is_eos"], "token_probability": token_prob}

            elapsed_seconds = time.perf_counter() - start_time
            generation_time_ms = round(elapsed_seconds * 1000, 2)
            tokens_per_second = round(generated_tokens / elapsed_seconds, 2) if elapsed_seconds > 0 else 0.0
            full_text = final_prompt + "".join(chunks)
            was_stopped = active_stop.is_set()

            logger.info(
                "Streamed %d tokens in %.2f ms (%.2f tok/s | stopped=%s | probs=%s)",
                generated_tokens, generation_time_ms, tokens_per_second, was_stopped, return_token_probs,
            )

            yield {
                "type": "done",
                "request_id": req_id,
                "stopped": was_stopped,
                "prompt": final_prompt,
                "generated_text": full_text,
                "prompt_tokens": prompt_tokens,
                "generated_tokens": generated_tokens,
                "generation_time_ms": generation_time_ms,
                "tokens_per_second": tokens_per_second,
                "parameters": params,
                "token_probabilities": collected_probs if return_token_probs else None,
            }
        finally:
            self._inference.unregister_stop_event(req_id)

    def stop_generation(self, request_id: str) -> bool:  # cancel an active stream by request_id
        return self._inference.trigger_stop(request_id)


generation_service = GenerationService()
