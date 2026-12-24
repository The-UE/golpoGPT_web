"""
Unit tests for the custom GPT architecture in Backend/model/:
  - embeddings.py (EmbeddingLayer, PositionalEmbedding)
  - multi_head_attention.py (MultiHeadAttention)
  - transformer.py (FeedForward, TransformerBlock)
  - gpt.py (GPT)

Uses a tiny CPU model so all architecture tests run in well under 1 second.

Run from project root:
    .\.venv\Scripts\python.exe -m unittest Backend/tests/test_model.py -v
"""

import sys
import unittest
from pathlib import Path

import torch

# Add Backend/model/ to sys.path so gpt.py's sibling imports resolve cleanly
BACKEND_DIR = Path(__file__).resolve().parents[1]
MODEL_DIR = BACKEND_DIR / "model"
for entry in (str(BACKEND_DIR), str(MODEL_DIR)):
    if entry not in sys.path:
        sys.path.insert(0, entry)

from embeddings import EmbeddingLayer, PositionalEmbedding
from gpt import GPT
from multi_head_attention import MultiHeadAttention
from transformer import FeedForward, TransformerBlock


class TestGPTModelArchitecture(unittest.TestCase):
    """Tests shapes, causal masking, weight tying, and forward/loss behavior."""

    def setUp(self) -> None:
        """Build a small, fast GPT config for each test."""
        torch.manual_seed(0)
        self.vocab_size = 64
        self.embedding_dim = 32
        self.num_heads = 4
        self.num_layers = 2
        self.context_len = 16
        self.batch_size = 2
        self.seq_len = 8

    def test_embedding_and_positional_encoding_shapes(self) -> None:
        """Token embedding + sinusoidal positional embedding must output (B, T, embedding_dim)."""
        tok_emb = EmbeddingLayer(vocab_size=self.vocab_size, embedding_dim=self.embedding_dim)
        pos_emb = PositionalEmbedding(embedding_dim=self.embedding_dim, max_len=self.context_len)

        token_ids = torch.randint(0, self.vocab_size, (self.batch_size, self.seq_len))
        embedded = tok_emb(token_ids)
        with_pos = pos_emb(embedded)

        self.assertEqual(embedded.shape, (self.batch_size, self.seq_len, self.embedding_dim))
        self.assertEqual(with_pos.shape, (self.batch_size, self.seq_len, self.embedding_dim))
        # Adding positional info should change the tensor values
        self.assertFalse(torch.allclose(embedded, with_pos))

    def test_multi_head_attention_is_strictly_causal(self) -> None:
        """
        Causal mask check: changing ONLY the last token in a sequence must NOT change
        attention outputs for any earlier token (no peeking into the future!).
        """
        attn = MultiHeadAttention(
            embedding_dim=self.embedding_dim,
            num_heads=self.num_heads,
            context_len=self.context_len,
            dropout=0.0,  # Disable dropout so the comparison is deterministic
        )
        attn.eval()

        x1 = torch.randn(1, 5, self.embedding_dim)
        x2 = x1.clone()
        x2[:, -1, :] += 10.0  # Perturb ONLY the final token position (index 4)

        with torch.inference_mode():
            out1 = attn(x1)
            out2 = attn(x2)

        # Positions 0..3 must be identical because causal attention cannot see position 4
        self.assertTrue(torch.allclose(out1[:, :4, :], out2[:, :4, :], atol=1e-6))
        # Position 4 itself SHOULD change
        self.assertFalse(torch.allclose(out1[:, 4, :], out2[:, 4, :], atol=1e-6))

    def test_multi_head_attention_rejects_indivisible_heads(self) -> None:
        """embedding_dim must be evenly divisible by num_heads."""
        with self.assertRaises(AssertionError):
            MultiHeadAttention(embedding_dim=32, num_heads=5, context_len=16)

    def test_feed_forward_and_transformer_block_preserve_shape(self) -> None:
        """Both FeedForward and TransformerBlock must preserve (B, T, embedding_dim)."""
        x = torch.randn(self.batch_size, self.seq_len, self.embedding_dim)

        ffn = FeedForward(embedding_dim=self.embedding_dim, expansion=4, dropout=0.0)
        block = TransformerBlock(
            embedding_dim=self.embedding_dim,
            num_heads=self.num_heads,
            context_len=self.context_len,
            dropout=0.0,
        )

        self.assertEqual(ffn(x).shape, x.shape)
        self.assertEqual(block(x).shape, x.shape)

    def test_gpt_forward_without_and_with_targets(self) -> None:
        """GPT returns (logits, None) without targets, and (logits, scalar_loss) with targets."""
        model = GPT(
            vocab_size=self.vocab_size,
            embedding_dim=self.embedding_dim,
            num_heads=self.num_heads,
            num_layers=self.num_layers,
            context_len=self.context_len,
            dropout=0.0,
        )
        model.eval()

        token_ids = torch.randint(0, self.vocab_size, (self.batch_size, self.seq_len))
        targets = torch.randint(0, self.vocab_size, (self.batch_size, self.seq_len))

        with torch.inference_mode():
            logits, loss_none = model(token_ids)
            logits_with_target, loss = model(token_ids, targets=targets)

        self.assertEqual(logits.shape, (self.batch_size, self.seq_len, self.vocab_size))
        self.assertIsNone(loss_none)
        self.assertEqual(logits_with_target.shape, logits.shape)
        self.assertIsNotNone(loss)
        self.assertEqual(loss.ndim, 0)  # Scalar cross-entropy loss
        self.assertGreater(loss.item(), 0.0)

    def test_gpt_weight_tying(self) -> None:
        """lm_head.weight and token_embedding.embedding.weight must share the exact same tensor."""
        model = GPT(
            vocab_size=self.vocab_size,
            embedding_dim=self.embedding_dim,
            num_heads=self.num_heads,
            num_layers=self.num_layers,
            context_len=self.context_len,
        )
        self.assertIs(model.lm_head.weight, model.token_embedding.embedding.weight)


if __name__ == "__main__":
    unittest.main()
