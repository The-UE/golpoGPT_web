"""Comprehensive unit tests for services/api.py, utils/formatting.py, and components/token_chips.py."""

from __future__ import annotations

import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

FRONTEND_DIR = Path(__file__).resolve().parent.parent
if str(FRONTEND_DIR) not in sys.path:
    sys.path.insert(0, str(FRONTEND_DIR))

from components.token_chips import build_timeline_strip_html, build_token_chips_html  # noqa: E402
from services import api  # noqa: E402
from utils import formatting  # noqa: E402


class TestFormattingHelpers(unittest.TestCase):
    """Tests for prefix stripping, space markers, escaping, and Top-10 extraction."""

    def test_strip_story_prefix_structured_and_simple(self) -> None:
        self.assertEqual(
            formatting.strip_story_prefix(
                "Topic: a lost puppy | Theme: friendship | Style: gentle\nStory: In a quiet village,"
            ),
            "In a quiet village,",
        )
        self.assertEqual(
            formatting.strip_story_prefix("Story: Once upon a time"),
            "Once upon a time",
        )
        self.assertEqual(
            formatting.strip_story_prefix("Story:Once upon a time"),
            "Once upon a time",
        )
        self.assertEqual(
            formatting.strip_story_prefix("Topic: space | Theme:  | Style: \nStory:"),
            "",
        )
        self.assertEqual(
            formatting.strip_story_prefix("Plain opening sentence."),
            "Plain opening sentence.",
        )

    def test_extract_continuation_removes_prompt_prefix(self) -> None:
        prompt = "Topic: a lost puppy | Theme: friendship | Style: gentle\nStory: In a quiet village,"
        full = prompt + " a small puppy wandered home."
        self.assertEqual(
            formatting.extract_continuation(full, prompt, "In a quiet village,"),
            " a small puppy wandered home.",
        )
        self.assertEqual(
            formatting.extract_continuation("Story: Hello world", "", "Hello"),
            " world",
        )

    def test_format_token_display_space_markers_and_newlines(self) -> None:
        self.assertEqual(formatting.format_token_display(" hello\nworld\t!", True), "·hello↵world⇥!")
        self.assertEqual(formatting.format_token_display(" hello\nworld\t!", False), " hello↵world⇥!")

    def test_escape_text_prevents_html_injection(self) -> None:
        raw = '<script>alert("xss")</script>&<|endoftext|>'
        escaped = formatting.escape_text(raw)
        self.assertNotIn("<script>", escaped)
        self.assertIn("&lt;script&gt;", escaped)
        self.assertIn("&quot;xss&quot;", escaped)
        self.assertIn("&lt;|endoftext|&gt;", escaped)

    def test_token_chips_html_escapes_malicious_tokens(self) -> None:
        tokens = [
            {
                "index": 0,
                "token_id": 8191,
                "text": '<img src=x onerror="alert(1)">',
                "byte_hex": "3c",
                "byte_length": 1,
                "is_special": True,
            }
        ]
        rendered = build_token_chips_html(tokens, show_space_markers=True)
        self.assertNotIn("<img ", rendered)
        self.assertIn("&lt;img·src=x·onerror=&quot;alert(1)&quot;&gt;", rendered)

    def test_timeline_strip_html_strips_prefix_and_highlights_active_step(self) -> None:
        steps = [
            {
                "step": 0,
                "selected_token_text": " a",
                "selected_token_probability": 0.6141,
                "selected_token_rank": 0,
            },
            {
                "step": 1,
                "selected_token_text": " <puppy>",
                "selected_token_probability": 0.42,
                "selected_token_rank": 1,
            },
        ]
        html_out = build_timeline_strip_html(
            "Topic: puppy | Theme: kind | Style: calm\nStory: In a quiet village,",
            steps,
            current_idx=1,
            show_space_markers=True,
        )
        self.assertNotIn("Topic:", html_out)
        self.assertNotIn("Story:", html_out)
        self.assertIn("In a quiet village,", html_out)
        self.assertNotIn("<puppy>", html_out)
        self.assertIn("&lt;puppy&gt;", html_out)
        self.assertIn("background:#FFB627;color:#14213D", html_out)

    def test_extract_top_candidates_returns_up_to_10_sorted(self) -> None:
        step = {
            "selected_token_id": 103,
            "selected_token_rank": 2,
            "top_k_token_ids": [100 + i for i in range(15)],
            "top_k_token_texts": [f" tok{i}" for i in range(15)],
            "top_k_probabilities": [round(0.30 - i * 0.015, 4) for i in range(15)],
        }
        cands = formatting.extract_top_candidates(step, limit=10, show_space_markers=True)
        self.assertEqual(len(cands), 10)
        self.assertEqual(cands[0]["display_text"], "·tok0")
        self.assertEqual(cands[0]["rank"], 1)
        self.assertFalse(cands[0]["is_selected"])
        self.assertTrue(cands[3]["is_selected"])  # token_id 103 is index 3
        self.assertEqual(cands[9]["rank"], 10)

        # Ensure descending probability order even if input were unsorted
        shuffled = {
            "selected_token_id": 2,
            "selected_token_rank": 0,
            "top_k_token_ids": [1, 2, 3],
            "top_k_token_texts": [" low", " high", " mid"],
            "top_k_probabilities": [0.1, 0.6, 0.3],
        }
        sorted_cands = formatting.extract_top_candidates(shuffled, limit=10, show_space_markers=False)
        self.assertEqual([c["token_id"] for c in sorted_cands], [2, 3, 1])
        self.assertTrue(sorted_cands[0]["is_selected"])

    def test_misc_formatting_helpers(self) -> None:
        self.assertEqual(formatting.format_param_count(24440064), "24.4M")
        self.assertEqual(formatting.format_param_count(None), "—")
        self.assertEqual(
            formatting.format_settings_summary({"temperature": 0.8, "top_k": 50, "max_new_tokens": 250}),
            "0.8 · K50 · 250",
        )
        self.assertEqual(
            formatting.format_settings_summary({"temperature": 1.25, "top_k": 0, "max_new_tokens": 120}),
            "1.25 · KAll · 120",
        )
        self.assertEqual(formatting.parse_optional_seed(""), (None, None))
        self.assertEqual(formatting.parse_optional_seed("42"), (42, None))
        val, err = formatting.parse_optional_seed("abc")
        self.assertIsNone(val)
        self.assertIsNotNone(err)
        self.assertEqual(
            formatting.make_story_title(opening="Story: In a quiet village,", max_len=25),
            "In a quiet village,",
        )
        self.assertEqual(formatting.format_byte_hex_display("4f6e6365"), "4f6e6365")
        self.assertEqual(
            formatting.format_byte_hex_display("3c7c656e646f66746578747c3e"),
            "3c7c…7c3e",
        )

    def test_timeline_strip_rolling_window_caps_height_and_keeps_active_token(self) -> None:
        steps = [
            {
                "step": i,
                "selected_token_text": f" t{i}",
                "selected_token_probability": 0.5,
                "selected_token_rank": 0,
            }
            for i in range(50)
        ]
        html_out = build_timeline_strip_html(
            "Story: Opening text",
            steps,
            current_idx=45,
            show_space_markers=True,
            max_visible_tokens=32,
        )
        self.assertIn("max-height:112px;overflow-y:auto;display:flex;flex-direction:column-reverse", html_out)
        self.assertIn("…</span>", html_out)
        self.assertIn("·t45", html_out)
        self.assertNotIn("·t0<", html_out)
        self.assertIn("background:#FFB627;color:#14213D", html_out)


class TestApiClient(unittest.TestCase):
    """Tests for services/api.py base URL, endpoints, NDJSON streaming, and error mapping."""

    def test_base_url_precedence(self) -> None:
        with patch.dict(os.environ, {"API_URL": "http://api:9000/", "BACKEND_URL": "http://b:8000"}, clear=True):
            self.assertEqual(api.get_base_url(), "http://api:9000")
        with patch.dict(os.environ, {"BACKEND_URL": "http://backend:8000/"}, clear=True):
            self.assertEqual(api.get_base_url(), "http://backend:8000")
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(api.get_base_url(), "http://localhost:8000")

    def test_get_health_and_model_info_success(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/health":
                return httpx.Response(
                    200,
                    json={
                        "status": "OK",
                        "model_loaded": True,
                        "device": "cuda",
                        "model_error": None,
                        "load_time_seconds": 3.89,
                    },
                )
            if request.url.path == "/model/info":
                return httpx.Response(
                    200,
                    json={
                        "device": "cuda",
                        "vocab_size": 8192,
                        "context_len": 512,
                        "end_of_text_id": 8191,
                        "parameters": 24440064,
                        "best_val_loss": 1.8493,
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
                    },
                )
            return httpx.Response(404)

        client = httpx.Client(transport=httpx.MockTransport(handler))
        try:
            health = api.get_health(base_url="http://test", client=client)
            self.assertTrue(health["model_loaded"])
            self.assertEqual(health["device"], "cuda")

            info = api.get_model_info(base_url="http://test", client=client)
            self.assertEqual(info["parameters"], 24440064)
            self.assertEqual(info["architecture"]["num_layers"], 12)
        finally:
            client.close()

    def test_tokenize_and_stop_endpoints(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/tokenize":
                body = json.loads(request.content.decode("utf-8"))
                return httpx.Response(
                    200,
                    json={
                        "text": body["text"],
                        "decoded_text": body["text"],
                        "token_count": 2,
                        "char_count": len(body["text"]),
                        "byte_count": len(body["text"].encode("utf-8")),
                        "vocab_size": 8192,
                        "tokens": [
                            {"index": 0, "token_id": 1, "text": "Hi", "byte_hex": "4869", "byte_length": 2, "is_special": False},
                            {"index": 1, "token_id": 2, "text": "!", "byte_hex": "21", "byte_length": 1, "is_special": False},
                        ],
                    },
                )
            if request.url.path == "/generate/stop/req123":
                return httpx.Response(200, json={"request_id": "req123", "stopped": True})
            return httpx.Response(404)

        client = httpx.Client(transport=httpx.MockTransport(handler))
        try:
            tok = api.tokenize_text("Hi!", base_url="http://test", client=client)
            self.assertEqual(tok["token_count"], 2)
            stopped = api.stop_generation("req123", base_url="http://test", client=client)
            self.assertTrue(stopped["stopped"])
        finally:
            client.close()

    def test_error_mapping_400_422_503_and_offline(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/generate":
                payload = json.loads(request.content.decode("utf-8"))
                code = payload.get("code")
                if code == 400:
                    return httpx.Response(400, json={"detail": "Prompt cannot be empty."})
                if code == 422:
                    return httpx.Response(
                        422,
                        json={
                            "detail": [
                                {
                                    "loc": ["body", "max_new_tokens"],
                                    "msg": "Input should be less than or equal to 512",
                                }
                            ]
                        },
                    )
                if code == 503:
                    return httpx.Response(503, json={"detail": "Model is not loaded: weights missing"})
            if request.url.path == "/health":
                raise httpx.ConnectError("Connection refused")
            return httpx.Response(500)

        client = httpx.Client(transport=httpx.MockTransport(handler))
        try:
            with self.assertRaises(api.ApiError) as ctx400:
                list(api.stream_generate({"code": 400}, base_url="http://test", client=client))
            self.assertEqual(ctx400.exception.status_code, 400)
            self.assertIn("Prompt cannot be empty", ctx400.exception.message)

            with self.assertRaises(api.ApiError) as ctx422:
                list(api.stream_generate({"code": 422}, base_url="http://test", client=client))
            self.assertEqual(ctx422.exception.status_code, 422)
            self.assertIn("max_new_tokens", ctx422.exception.message)

            with self.assertRaises(api.ApiError) as ctx503:
                list(api.stream_generate({"code": 503}, base_url="http://test", client=client))
            self.assertEqual(ctx503.exception.status_code, 503)
            self.assertIn("Model is not loaded", ctx503.exception.message)

            with self.assertRaises(api.ApiError) as ctx_off:
                api.get_health(base_url="http://test", client=client)
            self.assertIsNone(ctx_off.exception.status_code)
            self.assertIn("Cannot reach", ctx_off.exception.message)
        finally:
            client.close()

    def test_stream_generate_ndjson_and_request_id_callback(self) -> None:
        lines = [
            json.dumps({"type": "start", "request_id": "abc999", "prompt": "Story: Hi", "prompt_tokens": 3, "parameters": {}}),
            json.dumps({"type": "token", "text": " there", "is_eos": False, "token_probability": None}),
            json.dumps({"type": "done", "request_id": "abc999", "stopped": False, "prompt": "Story: Hi", "generated_text": "Story: Hi there", "prompt_tokens": 3, "generated_tokens": 1, "generation_time_ms": 20.0, "tokens_per_second": 50.0, "parameters": {}, "token_probabilities": None}),
        ]
        ndjson_body = ("\n".join(lines) + "\n").encode("utf-8")

        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                content=ndjson_body,
                headers={"Content-Type": "application/x-ndjson", "X-Request-Id": "abc999"},
            )

        seen_ids: list[str] = []
        client = httpx.Client(transport=httpx.MockTransport(handler))
        try:
            events = list(
                api.stream_generate(
                    {"story_start": "Hi"},
                    on_request_id=seen_ids.append,
                    base_url="http://test",
                    client=client,
                )
            )
            self.assertEqual([e["type"] for e in events], ["start", "token", "done"])
            self.assertEqual(seen_ids, ["abc999"])
        finally:
            client.close()


if __name__ == "__main__":
    unittest.main()
