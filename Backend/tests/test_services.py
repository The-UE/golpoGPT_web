"""
Unit + Integration tests for implemented Phase 1 backend modules:
  - app/core/config.py (settings)
  - app/core/logging_config.py (setup_logging, get_logger)
  - app/services/model_loader_service.py (ModelLoader)
  - app/services/inference_service.py (_serialize_token_log, InferenceService)

Run from project root:
    .\.venv\Scripts\python.exe -m unittest Backend/tests/test_inference_service.py -v
"""

import json
import sys
import unittest
from pathlib import Path
from typing import Any

import torch

# Ensure `from app...` works regardless of where the test runner is invoked from
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings
from app.core.logging_config import get_logger, setup_logging
from app.services.inference_service import InferenceService, _serialize_token_log
from app.services.model_loader_service import ModelLoader

# Expected keys for each step when return_token_probs=True
EXPECTED_TOKEN_LOG_KEYS = {
    "step",
    "context_text",
    "selected_token_id",
    "selected_token_text",
    "selected_token_probability",
    "selected_token_rank",
    "top_k_token_ids",
    "top_k_token_texts",
    "top_k_probabilities",
}


class TestCoreAndUnitInferenceService(unittest.TestCase):
    """Fast unit tests (no 98 MB weights loaded) using fake/mocked objects."""

    def test_config_and_logging_setup(self) -> None:
        """Settings should point to existing weight files, and logging should initialize cleanly."""
        setup_logging()
        logger = get_logger("app.tests")

        self.assertEqual(logger.name, "app.tests")
        self.assertTrue(settings.model_config_path.exists())
        self.assertTrue(settings.model_weights_path.exists())
        self.assertTrue(settings.token_merges_path.exists())
        self.assertTrue(settings.model_vocab_path.exists())

    def test_model_loader_before_loading_raises_runtime_error(self) -> None:
        """Calling get_engine() before load_engine() must fail cleanly with RuntimeError."""
        fresh_loader = ModelLoader()
        self.assertFalse(fresh_loader.is_loaded)
        self.assertIsNone(fresh_loader.load_error)
        self.assertIsNone(fresh_loader.load_time_seconds)

        with self.assertRaises(RuntimeError):
            fresh_loader.get_engine()

    def test_serialize_token_log_converts_tensors_to_json_safe_types(self) -> None:
        """PyTorch tensors in raw token logs must become plain Python floats/lists for JSON."""
        raw_log = [
            {
                "step": 0,
                "context_text": "Story:",
                "selected_token_id": 42,
                "selected_token_text": " Once",
                # Simulate the exact 0-D and 1-D PyTorch tensors returned by InferenceEngine
                "selected_token_probability": torch.tensor(0.75),
                "selected_token_rank": 0,
                "top_k_token_ids": [42, 10],
                "top_k_token_texts": [" Once", " The"],
                "top_k_probabilities": torch.tensor([0.75, 0.25]),
            }
        ]

        serialized = _serialize_token_log(raw_log)
        self.assertEqual(len(serialized), 1)

        step0 = serialized[0]
        self.assertEqual(set(step0.keys()), EXPECTED_TOKEN_LOG_KEYS)
        self.assertIsInstance(step0["selected_token_probability"], float)
        self.assertIsInstance(step0["top_k_probabilities"], list)
        self.assertAlmostEqual(step0["selected_token_probability"], 0.75, places=6)
        self.assertAlmostEqual(step0["top_k_probabilities"][1], 0.25, places=6)

        # Must serialize to JSON without raising TypeError
        json_str = json.dumps(serialized)
        self.assertIn('"selected_token_rank": 0', json_str)

    def test_inference_service_with_fake_engine(self) -> None:
        """
        Verify InferenceService delegates properly using a tiny fake engine
        (demonstrates why passing `loader=` into __init__ makes testing super fast!).
        """

        class FakeTokenizer:
            def encode(self, text: str) -> list[int]:
                return [1, 2, 3]

        class FakeEngine:
            tokenizer = FakeTokenizer()

            def build_prompt(self, topic=None, theme=None, style=None, story_start="") -> str:
                return f"Topic: {topic} | Theme: {theme} | Style: {style}\nStory: {story_start}"

            def generate_text(self, **kwargs: Any) -> Any:
                if kwargs.get("return_token_probs"):
                    return (
                        "Story: hello",
                        [
                            {
                                "step": 0,
                                "context_text": "Story:",
                                "selected_token_id": 1,
                                "selected_token_text": " hello",
                                "selected_token_probability": torch.tensor(0.9),
                                "selected_token_rank": 0,
                                "top_k_token_ids": [1, 2],
                                "top_k_token_texts": [" hello", " hi"],
                                "top_k_probabilities": torch.tensor([0.9, 0.1]),
                            }
                        ],
                    )
                return "Story: hello"

        class FakeLoader:
            def get_engine(self) -> FakeEngine:
                return FakeEngine()

        service = InferenceService(loader=FakeLoader())  # type: ignore[arg-type]

        prompt = service.build_prompt(topic="cats", theme="fun", style="short")
        self.assertIn("Topic: cats", prompt)
        self.assertEqual(service.count_tokens(prompt), 3)

        # Case 1: return_token_probs=False -> returns (text, None)
        text_only, probs_none = service.generate(
            prompt=prompt, max_new_tokens=5, temperature=0.8, top_k=5, return_token_probs=False
        )
        self.assertEqual(text_only, "Story: hello")
        self.assertIsNone(probs_none)

        # Case 2: return_token_probs=True -> returns (text, serialized_list)
        text_with_probs, probs = service.generate(
            prompt=prompt, max_new_tokens=5, temperature=0.8, top_k=5, return_token_probs=True
        )
        self.assertEqual(text_with_probs, "Story: hello")
        self.assertIsNotNone(probs)
        self.assertEqual(probs[0]["selected_token_text"], " hello")
        self.assertIsInstance(probs[0]["selected_token_probability"], float)


class TestInferenceServiceIntegration(unittest.TestCase):
    """Real integration tests using the actual trained GolpoGPT weights."""

    @classmethod
    def setUpClass(cls) -> None:
        """Load the real 98 MB model ONCE and share it across all integration tests."""
        cls.loader = ModelLoader()
        cls.loader.load_engine()
        cls.service = InferenceService(loader=cls.loader)

    @classmethod
    def tearDownClass(cls) -> None:
        """Release model memory when tests finish."""
        cls.loader.unload_engine()

    def test_real_model_loaded_and_metadata_valid(self) -> None:
        """ModelLoader should load golpo_gpt_weights.pt and expose accurate metadata."""
        self.assertTrue(self.loader.is_loaded)
        self.assertIsNone(self.loader.load_error)
        self.assertIsNotNone(self.loader.load_time_seconds)

        info = self.loader.get_model_info()
        self.assertEqual(info["vocab_size"], 8192)
        self.assertEqual(info["context_len"], 512)
        self.assertEqual(info["end_of_text_id"], 8191)
        self.assertEqual(info["parameters"], 24440064)

    def test_real_generation_determinism_and_probabilities(self) -> None:
        """
        With the same seed, return_token_probs=False and True must produce identical stories,
        and the probability log must be valid JSON with probabilities summing to ~1.0.
        """
        prompt = self.service.build_prompt(
            topic="a lost puppy", theme="friendship", style="gentle"
        )
        self.assertGreater(self.service.count_tokens(prompt), 0)

        text_plain, log_none = self.service.generate(
            prompt=prompt,
            max_new_tokens=15,
            temperature=0.7,
            top_k=5,
            seed=42,
            return_token_probs=False,
        )
        self.assertIsNone(log_none)
        self.assertTrue(text_plain.startswith(prompt))

        text_probs, token_log = self.service.generate(
            prompt=prompt,
            max_new_tokens=15,
            temperature=0.7,
            top_k=5,
            seed=42,
            return_token_probs=True,
        )
        self.assertEqual(text_plain, text_probs)
        self.assertIsNotNone(token_log)
        self.assertGreater(len(token_log), 0)

        # Validate every logged step's keys, math, rank consistency, and JSON serializability
        for i, step in enumerate(token_log):
            self.assertEqual(set(step.keys()), EXPECTED_TOKEN_LOG_KEYS)
            self.assertEqual(step["step"], i)

            probs = step["top_k_probabilities"]
            rank = step["selected_token_rank"]
            self.assertEqual(len(probs), 5)
            self.assertAlmostEqual(sum(probs), 1.0, places=4)
            self.assertEqual(step["top_k_token_ids"][rank], step["selected_token_id"])
            self.assertEqual(step["top_k_token_texts"][rank], step["selected_token_text"])
            self.assertAlmostEqual(probs[rank], step["selected_token_probability"], places=6)

        # Final check: the entire response must serialize cleanly to JSON for FastAPI
        encoded_json = json.dumps(token_log)
        self.assertIsInstance(encoded_json, str)


if __name__ == "__main__":
    unittest.main()
