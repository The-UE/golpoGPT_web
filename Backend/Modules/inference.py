from pathlib import Path
from typing import Any, Optional, Union
import json
import sys
import time
import torch

# Ensure repository root is importable when running this file directly
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from Modules.gpt import GPT
from Modules.tokenizer import BPETokenizer

# Configs
WEIGHTS = ROOT / "weights"
CONFIG_PATH = WEIGHTS / "model_config.json"
MODEL_PATH = WEIGHTS / "golpo_gpt_weights.pt"
MERGES_PATH = WEIGHTS / "merged_rules.json"
VOCAB_PATH = WEIGHTS / "vocab.json"

MAX_NEW_TOKENS = 250
TEMPERATURE = 0.8
TOP_K = 50
SEED = 42

_UNSET = object()


class inference_mode:
    def __init__(
        self,
        config_path: Union[str, Path] = CONFIG_PATH,
        model_path: Union[str, Path] = MODEL_PATH,
        merges_path: Union[str, Path] = MERGES_PATH,
        vocab_path: Union[str, Path] = VOCAB_PATH,
        device: Optional[str] = None,
    ):
        self.config_path = Path(config_path)
        self.model_path = Path(model_path)
        self.merges_path = Path(merges_path)
        self.vocab_path = Path(vocab_path)

        for path in [self.config_path, self.model_path, self.merges_path, self.vocab_path]:
            if not path.exists():
                raise FileNotFoundError(f"{path} not found!")

        if device is None:
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        else:
            self.device = torch.device(device)

        # Load config
        with open(self.config_path, "r", encoding="utf-8") as f:
            self.model_info = json.load(f)
        self.model_config = dict(self.model_info["model_config"])
        self.end_of_text_id = self.model_info["end_of_text_id"]

        # Load tokenizer
        self.tokenizer = BPETokenizer()
        self.vocab, self.merges = self.tokenizer.load_tokenizer(str(self.merges_path))
        assert len(self.vocab) == self.model_config["vocab_size"], "vocab size does not match model_config.json"
        assert self.tokenizer.EOT_id == self.end_of_text_id, "<|endoftext|> id does not match model_config.json"

        # Map max_len -> context_len to match GPT.__init__
        gpt_kwargs = dict(self.model_config)
        if "max_len" in gpt_kwargs and "context_len" not in gpt_kwargs:
            gpt_kwargs["context_len"] = gpt_kwargs.pop("max_len")

        # Load model
        self.model = GPT(**gpt_kwargs).to(self.device)
        state_dict = torch.load(self.model_path, map_location=self.device, weights_only=True)
        self.model.load_state_dict(state_dict)
        self.model.eval()

        self.vocab_size = self.model.vocab_size
        self.context_len = self.model.context_len

    def _set_seed(self, seed: Optional[int]) -> None:
        if seed is not None:
            torch.manual_seed(seed)
            if self.device.type == "cuda":
                torch.cuda.manual_seed_all(seed)

    @staticmethod
    def build_prompt(topic=None, theme=None, style=None, story_start=""):
        if topic is not None or theme is not None or style is not None:
            header = f"Topic: {topic or ''} | Theme: {theme or ''} | Style: {style or ''}\n"
        else:
            header = ""
        return f"{header}Story:{story_start}"

    def encode(self, text: str) -> torch.Tensor:
        token_ids = self.tokenizer.encode(text)
        if not token_ids:
            raise ValueError("Prompt produced zero tokens.")
        return torch.tensor([token_ids], dtype=torch.long, device=self.device)

    def decode(self, token_ids: Union[torch.Tensor, list[int]], skip_eos: bool = True) -> str:
        if isinstance(token_ids, torch.Tensor):
            ids = token_ids.squeeze(0).tolist() if token_ids.ndim == 2 else token_ids.tolist()
        else:
            ids = list(token_ids)
        if skip_eos and self.end_of_text_id is not None:
            ids = [tid for tid in ids if tid != self.end_of_text_id]
        return self.tokenizer.decode(ids)

    @torch.inference_mode()
    def generate(
        self,
        prompt: Optional[str] = None,
        topic: Optional[str] = None,
        theme: Optional[str] = None,
        style: Optional[str] = None,
        story_start: str = "",
        max_new_tokens: int = MAX_NEW_TOKENS,
        temperature: float = TEMPERATURE,
        top_k: Optional[int] = TOP_K,
        seed: Optional[int] = None,
        stop_on_eos: bool = True,
        return_tokens: bool = False,
    ) -> Union[str, torch.Tensor]:
        self.model.eval()
        self._set_seed(seed)

        if prompt is None:
            prompt = self.build_prompt(
                topic=topic,
                theme=theme,
                style=style,
                story_start=story_start,
            )

        token_ids = self.encode(prompt)
        safe_temperature = max(float(temperature), 1e-8)
        effective_top_k = (
            min(int(top_k), self.vocab_size)
            if top_k is not None and int(top_k) > 0
            else None
        )

        for _ in range(max_new_tokens):
            context = token_ids[:, -self.context_len:]   # crop to context size
            logits, _ = self.model(context)
            logits = logits[:, -1, :].float() / safe_temperature   # only the last position predicts the next token

            if effective_top_k is not None:
                top_values, _ = torch.topk(logits, effective_top_k)
                logits[logits < top_values[:, [-1]]] = float("-inf")

            probs = torch.softmax(logits, dim=-1)
            next_token = torch.multinomial(probs, num_samples=1)   # (B, 1)

            if stop_on_eos and self.end_of_text_id is not None and next_token.item() == self.end_of_text_id:
                break

            token_ids = torch.cat([token_ids, next_token], dim=1)

        if return_tokens:
            return token_ids
        return self.decode(token_ids)

    # MODIFIED FOR WEB APP:
    # Exposes step-by-step next-token probabilities, post-top-k renormalized
    # sampling probabilities, candidate eligibility, and the exact sampled token
    # for the web application's live probability histogram without altering
    # training or original CLI/notebook generation behavior.
    @torch.inference_mode()
    def generate_with_probabilities(
        self,
        token_ids: Union[torch.Tensor, str],
        max_new_tokens: int = MAX_NEW_TOKENS,
        temperature: float = TEMPERATURE,
        top_k: Optional[int] = TOP_K,
        eos_token_id: Any = _UNSET,
        top_n_candidates: int = 50,
        seed: Optional[int] = None,
    ):
        if isinstance(token_ids, str):
            token_ids = self.encode(token_ids)
        else:
            token_ids = token_ids.to(device=self.device, dtype=torch.long)

        if token_ids.ndim != 2 or token_ids.size(0) != 1 or token_ids.size(1) == 0:
            raise ValueError("token_ids must have shape (1, seq_len) with seq_len >= 1")

        if eos_token_id is _UNSET:
            eos_token_id = self.end_of_text_id

        self.model.eval()
        self._set_seed(seed)

        safe_temperature = max(float(temperature), 1e-8)
        effective_top_k = (
            min(int(top_k), self.vocab_size)
            if top_k is not None and int(top_k) > 0
            else None
        )
        top_n = min(max(int(top_n_candidates), 1), self.vocab_size)

        for step in range(1, max_new_tokens + 1):
            context = token_ids[:, -self.context_len:]  # crop to model context window
            logits, _ = self.model(context)
            last_logits = logits[0, -1, :].float()
            scaled_logits = last_logits / safe_temperature

            # Temperature-adjusted raw probabilities across the full vocabulary
            raw_probs = torch.softmax(scaled_logits, dim=-1)

            if effective_top_k is not None:
                _, top_k_indices = torch.topk(scaled_logits, effective_top_k)
                eligible_mask = torch.zeros_like(scaled_logits, dtype=torch.bool)
                eligible_mask.scatter_(0, top_k_indices, True)
                filtered_logits = scaled_logits.masked_fill(~eligible_mask, float("-inf"))
                sampling_probs = torch.softmax(filtered_logits, dim=-1)
            else:
                eligible_mask = torch.ones_like(scaled_logits, dtype=torch.bool)
                sampling_probs = raw_probs

            next_token = torch.multinomial(sampling_probs, num_samples=1)

            # MODIFIED FOR WEB APP: gather everything the UI needs into ONE tensor and
            # perform a single device->host transfer per step (instead of many .item() /
            # .tolist() syncs). Token ids (< 2**24) are exactly representable as float32.
            display_probs, display_indices = torch.topk(raw_probs, top_n)
            selected_raw_t = raw_probs[next_token]
            packed = torch.cat(
                [
                    display_probs,
                    sampling_probs[display_indices],
                    eligible_mask[display_indices].float(),
                    display_indices.float(),
                    selected_raw_t,
                    sampling_probs[next_token],
                    next_token.float(),
                    eligible_mask[next_token].float(),
                    (raw_probs > selected_raw_t).sum().view(1).float(),
                ]
            ).tolist()
            cand_raw = packed[0:top_n]
            cand_samp = packed[top_n : 2 * top_n]
            cand_elig = [v > 0.5 for v in packed[2 * top_n : 3 * top_n]]
            cand_ids = [int(v) for v in packed[3 * top_n : 4 * top_n]]
            (
                selected_raw_p,
                selected_samp_p,
                selected_id_f,
                selected_elig_f,
                selected_rank_f,
            ) = packed[4 * top_n :]
            selected_id = int(selected_id_f)

            candidates = [
                {
                    "token_id": tid,
                    "rank": rank,
                    "probability": raw_p,
                    "sampling_probability": samp_p,
                    "eligible": elig,
                    "is_selected": tid == selected_id,
                    "in_top_n": True,
                }
                for rank, (tid, raw_p, samp_p, elig) in enumerate(
                    zip(cand_ids, cand_raw, cand_samp, cand_elig), start=1
                )
            ]

            if selected_id not in cand_ids:
                selected_elig = selected_elig_f > 0.5
                selected_rank = int(selected_rank_f) + 1
                candidates.append(
                    {
                        "token_id": selected_id,
                        "rank": selected_rank,
                        "probability": selected_raw_p,
                        "sampling_probability": selected_samp_p,
                        "eligible": selected_elig,
                        "is_selected": True,
                        "in_top_n": False,
                    }
                )

            token_ids = torch.cat([token_ids, next_token.view(1, 1)], dim=1)
            is_eos = eos_token_id is not None and selected_id == eos_token_id

            yield {
                "step": step,
                "selected_token_id": selected_id,
                "selected_probability": selected_raw_p,
                "selected_sampling_probability": selected_samp_p,
                "is_eos": is_eos,
                "context_length_used": int(context.size(1)),
                "candidates": candidates,
            }

            if is_eos:
                break


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    engine = inference_mode()
    print(f"Loaded GolpoGPT on {engine.device} (vocab={engine.vocab_size}, context={engine.context_len})")

    prompt = engine.build_prompt(
        topic="Friendship",
        theme="Courage",
        style="Fairy Tale",
        story_start="",
    )

    t0 = time.perf_counter()
    token_ids = engine.generate(
        prompt=prompt,
        max_new_tokens=MAX_NEW_TOKENS,
        temperature=TEMPERATURE,
        top_k=TOP_K,
        seed=SEED,
        return_tokens=True,
    )
    elapsed = time.perf_counter() - t0

    prompt_len = engine.encode(prompt).size(1)
    generated_count = token_ids.size(1) - prompt_len
    print(f"\nGenerated {generated_count} tokens in {elapsed:.2f}s ({generated_count / max(elapsed, 1e-6):.1f} tok/s)\n")
    print(engine.decode(token_ids))
