"""
Unit tests for Backend/model/tokenizer.py (BPETokenizer).

Run from project root:
    .\.venv\Scripts\python.exe -m unittest Backend/tests/test_tokenizer.py -v
"""

import sys
import tempfile
import unittest
from pathlib import Path

# Add Backend/ and Backend/model/ to sys.path so imports work from any working directory
BACKEND_DIR = Path(__file__).resolve().parents[1]
MODEL_DIR = BACKEND_DIR / "model"
WEIGHTS_DIR = BACKEND_DIR / "weights"
for entry in (str(BACKEND_DIR), str(MODEL_DIR)):
    if entry not in sys.path:
        sys.path.insert(0, entry)

from tokenizer import ASSISTANT, END_OF_TEXT_TOKEN, USER, BPETokenizer


class TestBPETokenizer(unittest.TestCase):
    """Tests for loading, encoding, decoding, special tokens, and training BPETokenizer."""

    @classmethod
    def setUpClass(cls) -> None:
        """Load the trained GolpoGPT tokenizer ONCE for all tests in this class."""
        cls.merges_path = WEIGHTS_DIR / "merged_rules.json"
        cls.tokenizer = BPETokenizer()
        cls.vocab, cls.merges = cls.tokenizer.load_tokenizer(str(cls.merges_path))

    def test_loaded_vocab_size_and_special_tokens(self) -> None:
        """Verify vocab size matches model_config.json (8192) and special tokens are at the end."""
        self.assertEqual(len(self.vocab), 8192)
        self.assertEqual(self.tokenizer.EOT_id, 8191)

        # Every special token string must exist in special_to_id
        for token_bytes in (USER, ASSISTANT, END_OF_TEXT_TOKEN):
            token_str = token_bytes.decode("utf-8")
            self.assertIn(token_str, self.tokenizer.special_to_id)

    def test_roundtrip_english_story_prompt(self) -> None:
        """Encoding then decoding an English GolpoGPT prompt must return the exact original string."""
        sample = "Topic: friendship | Theme: kindness | Style: gentle\nStory: Once upon a time."
        token_ids = self.tokenizer.encode(sample)

        self.assertGreater(len(token_ids), 0)
        self.assertEqual(self.tokenizer.decode(token_ids), sample)

    def test_roundtrip_bengali_unicode_text(self) -> None:
        """Byte-level BPE + Bengali regex range (\\u0980-\\u09FF) must round-trip Bengali cleanly."""
        bengali_text = "একদিন একটি ছোট্ট কুকুরছানা ছিল।"
        token_ids = self.tokenizer.encode(bengali_text)

        self.assertGreater(len(token_ids), 0)
        self.assertEqual(self.tokenizer.decode(token_ids), bengali_text)

    def test_special_tokens_encode_as_single_ids(self) -> None:
        """Special tokens must NOT be split into individual characters/bytes when encoding."""
        user_str = USER.decode("utf-8")
        assistant_str = ASSISTANT.decode("utf-8")
        eot_str = END_OF_TEXT_TOKEN.decode("utf-8")

        text = f"{user_str}hello{assistant_str}world{eot_str}"
        token_ids = self.tokenizer.encode(text)

        self.assertEqual(token_ids[0], self.tokenizer.special_to_id[user_str])
        self.assertIn(self.tokenizer.special_to_id[assistant_str], token_ids)
        self.assertEqual(token_ids[-1], self.tokenizer.EOT_id)
        self.assertEqual(self.tokenizer.decode(token_ids), text)

    def test_train_save_and_reload_tiny_tokenizer(self) -> None:
        """Train a small tokenizer on temp text, save it, reload it, and verify identical encoding."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            corpus_file = tmp_path / "tiny_corpus.txt"
            vocab_file = tmp_path / "vocab.json"
            merges_file = tmp_path / "merges.json"

            corpus_file.write_text(
                "the cat sat on the mat<|endoftext|>the cat saw the hat<|endoftext|>",
                encoding="utf-8",
            )

            # Train a tiny vocab: 256 raw bytes + 10 merges + 3 special tokens = 269
            trained = BPETokenizer()
            trained.train_bpe(str(corpus_file), vocab_size=269, txt_chunk_size=1024)
            trained.save_tokenizer(vocab_path=str(vocab_file), merges_path=str(merges_file))

            # Reload into a brand-new tokenizer instance and verify outputs match
            reloaded = BPETokenizer()
            reloaded.load_tokenizer(str(merges_file))

            sample = "the cat sat on the mat"
            self.assertEqual(trained.encode(sample), reloaded.encode(sample))
            self.assertEqual(reloaded.decode(reloaded.encode(sample)), sample)


if __name__ == "__main__":
    unittest.main()
