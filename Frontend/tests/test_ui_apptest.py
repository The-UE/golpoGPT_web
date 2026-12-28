"""Headless Streamlit AppTest suite verifying all 6 GolpoGPT 24M screens end-to-end."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

FRONTEND_DIR = Path(__file__).resolve().parent.parent
APP_FILE = str(FRONTEND_DIR / "app.py")

if str(FRONTEND_DIR) not in sys.path:
    sys.path.insert(0, str(FRONTEND_DIR))

from services import api  # noqa: E402


def _mock_health(*args: Any, **kwargs: Any) -> dict[str, Any]:
    return {
        "status": "OK",
        "model_loaded": True,
        "device": "cuda",
        "model_error": None,
        "load_time_seconds": 3.89,
    }


def _mock_model_info(*args: Any, **kwargs: Any) -> dict[str, Any]:
    return {
        "device": "cuda",
        "vocab_size": 8192,
        "context_len": 512,
        "end_of_text_id": 8191,
        "parameters": 24440064,
        "best_val_loss": 1.84930658,
        "trained_steps": 20000,
        "load_time_seconds": 3.89,
        "architecture": {
            "vocab_size": 8192,
            "embedding_dim": 384,
            "num_heads": 6,
            "num_layers": 12,
            "context_len": 512,
            "dropout": 0.1,
        },
    }


def _mock_tokenize(text: str, *args: Any, **kwargs: Any) -> dict[str, Any]:
    words = text.split(" ") if text else []
    tokens = []
    for idx, word in enumerate(words):
        tok_txt = word if idx == 0 else f" {word}"
        raw_bytes = tok_txt.encode("utf-8")
        tokens.append(
            {
                "index": idx,
                "token_id": 100 + idx,
                "text": tok_txt,
                "byte_hex": raw_bytes.hex(),
                "byte_length": len(raw_bytes),
                "is_special": False,
            }
        )
    return {
        "text": text,
        "decoded_text": text,
        "token_count": len(tokens),
        "char_count": len(text),
        "byte_count": len(text.encode("utf-8")),
        "vocab_size": 8192,
        "tokens": tokens,
    }


def _make_step(step_idx: int, context: str, chosen_text: str, chosen_rank: int = 0) -> dict[str, Any]:
    top_ids = [200 + i for i in range(15)]
    top_texts = [chosen_text if i == chosen_rank else f" cand{i}" for i in range(15)]
    top_probs = [round(0.45 * (0.72**i), 4) for i in range(15)]
    return {
        "step": step_idx,
        "context_text": context,
        "selected_token_id": top_ids[chosen_rank],
        "selected_token_text": chosen_text,
        "selected_token_probability": top_probs[chosen_rank],
        "selected_token_rank": chosen_rank,
        "top_k_token_ids": top_ids,
        "top_k_token_texts": top_texts,
        "top_k_probabilities": top_probs,
    }


def _mock_stream_generate(payload: dict[str, Any], *args: Any, on_request_id=None, **kwargs: Any):
    req_id = "req_test_001"
    if on_request_id is not None:
        on_request_id(req_id)

    opening = payload.get("story_start") or ""
    if payload.get("topic") or payload.get("theme") or payload.get("style"):
        prompt = (
            f"Topic: {payload.get('topic') or ''} | "
            f"Theme: {payload.get('theme') or ''} | "
            f"Style: {payload.get('style') or ''}\n"
            f"Story: {opening}"
        )
    else:
        prompt = f"Story: {opening}"

    step0 = _make_step(0, prompt, " a", chosen_rank=0)
    step1 = _make_step(1, prompt + " a", " puppy", chosen_rank=2)
    step2 = _make_step(2, prompt + " a puppy", ".", chosen_rank=0)
    steps = [step0, step1, step2]

    yield {"type": "start", "request_id": req_id, "prompt": prompt, "prompt_tokens": 8, "parameters": payload}
    yield {"type": "token", "text": " a", "is_eos": False, "token_probability": step0}
    yield {"type": "token", "text": " puppy", "is_eos": False, "token_probability": step1}
    yield {"type": "token", "text": ".", "is_eos": False, "token_probability": step2}
    yield {"type": "token", "text": "", "is_eos": True, "token_probability": None}
    yield {
        "type": "done",
        "request_id": req_id,
        "stopped": False,
        "prompt": prompt,
        "generated_text": prompt + " a puppy.",
        "prompt_tokens": 8,
        "generated_tokens": 3,
        "generation_time_ms": 58.0,
        "tokens_per_second": 51.7,
        "parameters": payload,
        "token_probabilities": steps,
    }


class TestStreamlitScreens(unittest.TestCase):
    """End-to-end headless UI tests covering all 6 screens with AppTest."""

    def setUp(self) -> None:
        api.clear_health_cache()
        api.clear_model_info_cache()

    def test_story_empty_and_active_flow(self) -> None:
        with (
            patch("services.api.get_health", side_effect=_mock_health),
            patch("services.api.stream_generate", side_effect=_mock_stream_generate),
        ):
            at = AppTest.from_file(APP_FILE, default_timeout=10).run()
            self.assertFalse(at.exception, f"Unexpected exception: {at.exception}")

            all_md = "\n".join(m.value for m in at.markdown)
            self.assertIn("How does your story begin?", all_md)
            self.assertIn("Online · CUDA", all_md)

            # Submit opening via chat_input
            at.chat_input(key="empty_story_chat_input").set_value("In a quiet village,").run()
            self.assertFalse(at.exception, f"Streaming exception: {at.exception}")

            all_md = "\n".join(m.value for m in at.markdown)
            self.assertIn("Finished", all_md)
            self.assertIn("In a quiet village,", all_md)
            self.assertIn("puppy", all_md)
            self.assertNotIn("Topic:", all_md)
            self.assertNotIn("Story:", all_md)
            self.assertEqual(len(at.session_state["stories"]), 1)
            self.assertEqual(len(at.session_state["stories"][0]["token_probabilities"]), 3)

    def test_custom_story_generate_and_error_retry(self) -> None:
        def failing_stream(*args: Any, **kwargs: Any):
            raise api.ApiError("The GolpoGPT model is not loaded on the server yet.", status_code=503)
            yield  # pragma: no cover

        with (
            patch("services.api.get_health", side_effect=_mock_health),
            patch("services.api.stream_generate", side_effect=failing_stream),
        ):
            at = AppTest.from_file(APP_FILE, default_timeout=10).run()
            at.button(key="pill_mode_custom").click().run()
            at.text_input(key="empty_custom_topic_input").set_value("a lost puppy")
            at.text_input(key="empty_custom_theme_input").set_value("friendship")
            at.text_input(key="empty_custom_style_input").set_value("gentle")
            at.button(key="pill_generate_custom").click().run()
            self.assertFalse(at.exception)

            all_md = "\n".join(m.value for m in at.markdown)
            self.assertIn("model is not loaded", all_md)

        # Retry succeeds once backend recovers
        with (
            patch("services.api.get_health", side_effect=_mock_health),
            patch("services.api.stream_generate", side_effect=_mock_stream_generate),
        ):
            story_id = at.session_state["stories"][0]["id"]
            at.button(key=f"retry_story_{story_id}").click().run()
            self.assertFalse(at.exception)
            all_md = "\n".join(m.value for m in at.markdown)
            self.assertIn("Finished", all_md)
            self.assertNotIn("Topic:", all_md)

    def test_timeline_displays_top_10_echarts_bars_with_gold_selection(self) -> None:
        with (
            patch("services.api.get_health", side_effect=_mock_health),
            patch("services.api.stream_generate", side_effect=_mock_stream_generate),
        ):
            at = AppTest.from_file(APP_FILE, default_timeout=10).run()
            at.chat_input(key="empty_story_chat_input").set_value("In a quiet village,").run()
            self.assertFalse(at.exception)

            at.switch_page("app_pages/timeline.py").run()
            self.assertFalse(at.exception)

            self.assertEqual(len(at.echarts_chart), 1)
            spec = at.echarts_chart[0].spec
            self.assertTrue(spec["grid"]["containLabel"])
            self.assertEqual(spec["grid"]["outerBoundsMode"], "none")
            y_labels = spec["yAxis"][0]["data"]
            bar_items = spec["series"][0]["data"]
            self.assertEqual(len(y_labels), 10)
            self.assertEqual(len(bar_items), 10)
            self.assertEqual(bar_items[0]["itemStyle"]["color"], "#FFB627")
            self.assertEqual(bar_items[1]["itemStyle"]["color"], "#4A5270")

            # Advance to step 2 (where rank #3 / index 2 was selected!)
            at.button(key="tl_next").click().run()
            self.assertFalse(at.exception)
            all_md = "\n".join(m.value for m in at.markdown)
            self.assertIn("Step 2 of 3", all_md)
            self.assertIn("Rank #3", all_md)
            spec2 = at.echarts_chart[0].spec
            self.assertEqual(spec2["series"][0]["data"][2]["itemStyle"]["color"], "#FFB627")

    def test_tokens_page_your_text_and_generated_story(self) -> None:
        with (
            patch("services.api.get_health", side_effect=_mock_health),
            patch("services.api.tokenize_text", side_effect=_mock_tokenize),
            patch("services.api.stream_generate", side_effect=_mock_stream_generate),
        ):
            at = AppTest.from_file(APP_FILE, default_timeout=10).run()
            at.chat_input(key="empty_story_chat_input").set_value("In a quiet village,").run()
            at.switch_page("app_pages/tokens.py").run()
            self.assertFalse(at.exception)

            # Click Tokenize on empty input -> encodes sample sentence
            at.button(key="tokens_submit_btn").click().run()
            self.assertFalse(at.exception)
            self.assertEqual(len(at.table), 1)
            self.assertEqual(list(at.table[0].value.columns), ["Token", "ID", "Bytes (hex)", "Special"])

            # Switch to Generated story tab
            at.button(key="tab_tokens_generated").click().run()
            self.assertFalse(at.exception)
            self.assertEqual(len(at.table), 1)

    def test_model_explorer_and_settings_pages(self) -> None:
        with (
            patch("services.api.get_health", side_effect=_mock_health),
            patch("services.api.get_model_info", side_effect=_mock_model_info),
        ):
            at = AppTest.from_file(APP_FILE, default_timeout=10).run()
            at.switch_page("app_pages/model.py").run()
            self.assertFalse(at.exception)

            all_md = "\n".join(m.value for m in at.markdown)
            for expected in ("Model Explorer", "24.4M", "12", "6", "512", "384", "8,192", "8191", "20,000", "1.8493", "CUDA"):
                self.assertIn(expected, all_md)

            at.switch_page("app_pages/settings.py").run()
            self.assertFalse(at.exception)
            at.slider(key="setting_max_new_tokens").set_value(120).run()
            self.assertEqual(at.session_state["settings"]["max_new_tokens"], 120)

            at.text_input(key="setting_seed_text").set_value("not_a_num").run()
            self.assertTrue(any("whole number" in c.value for c in at.caption))

            at.button(key="settings_reset_btn").click().run()
            self.assertEqual(at.session_state["settings"]["max_new_tokens"], 250)
            self.assertEqual(at.session_state["settings"]["temperature"], 0.8)
            self.assertEqual(at.session_state["settings"]["top_k"], 50)


if __name__ == "__main__":
    unittest.main()
