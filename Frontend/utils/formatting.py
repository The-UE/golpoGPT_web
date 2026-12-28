"""Formatting, prefix stripping, escaping, and candidate extraction helpers."""

from __future__ import annotations

import html
import re
from typing import Any

TOKEN_CHIP_COLORS: tuple[str, ...] = (
    "#FFDF9A",
    "#FFC9C3",
    "#C3E0FF",
    "#B5EFEA",
    "#FFD3AE",
    "#BDF2D3",
    "#DBD3FF",
)

_PREFIX_PATTERN = re.compile(
    r"^(?:Topic:[^\n]*\r?\n)?Story:[ \t]?",
    flags=re.IGNORECASE,
)


def escape_text(text: str) -> str:
    """Escape untrusted model or user text for safe HTML embedding."""
    return html.escape(str(text), quote=True)


def format_token_display(text: str, show_space_markers: bool = True) -> str:
    """Format a token string for visual display (newlines, tabs, and optional space markers)."""
    rendered = text.replace("\r\n", "↵").replace("\n", "↵").replace("\r", "↵").replace("\t", "⇥")
    if show_space_markers:
        rendered = rendered.replace(" ", "·")
    return rendered


def format_byte_hex_display(byte_hex: str, max_len: int = 14) -> str:
    """Compact very long UTF-8 hex strings (e.g. special tokens) as `first4…last4`."""
    cleaned = str(byte_hex or "")
    if len(cleaned) <= max_len:
        return cleaned
    return f"{cleaned[:4]}…{cleaned[-4:]}"


def strip_story_prefix(text: str) -> str:
    """Remove GolpoGPT's internal `Topic: ... | Theme: ... | Style: ...\\nStory: ` prefix."""
    if not text:
        return ""
    return _PREFIX_PATTERN.sub("", text, count=1)


def extract_continuation(full_text: str, prompt_text: str, opening: str = "") -> str:
    """Extract only the model-generated continuation after the prompt/opening."""
    if prompt_text and full_text.startswith(prompt_text):
        return full_text[len(prompt_text):]

    cleaned = strip_story_prefix(full_text)
    clean_opening = strip_story_prefix(opening).lstrip()
    if clean_opening and cleaned.startswith(clean_opening):
        return cleaned[len(clean_opening):]
    return cleaned


def compose_clean_story(opening: str, generated_body: str) -> str:
    """Combine user opening and generated continuation cleanly without internal prefixes."""
    clean_opening = strip_story_prefix(opening).strip()
    if not clean_opening:
        return generated_body.lstrip() if generated_body.startswith(" ") else generated_body
    return f"{clean_opening}{generated_body}"


def make_story_title(
    opening: str = "",
    topic: str = "",
    theme: str = "",
    style: str = "",
    max_len: int = 38,
) -> str:
    """Build a concise, clean title for the sidebar history list and story header."""
    candidates = [
        strip_story_prefix(opening),
        topic,
        theme,
        style,
    ]
    raw = ""
    for candidate in candidates:
        collapsed = " ".join(candidate.strip().split())
        if collapsed:
            raw = collapsed
            break
    if not raw:
        return "Untitled story"
    if len(raw) <= max_len:
        return raw
    return raw[: max(1, max_len - 1)].rstrip() + "…"


def format_param_count(params: int | None) -> str:
    """Format model parameter count concisely (e.g., 24440064 -> '24.4M')."""
    if params is None:
        return "—"
    if params >= 1_000_000:
        return f"{params / 1_000_000:.1f}M"
    if params >= 1_000:
        return f"{params / 1_000:.1f}K"
    return str(params)


def format_temperature_compact(temperature: float) -> str:
    """Format temperature concisely for the composer summary pill."""
    rounded = round(float(temperature), 2)
    if abs(rounded * 10 - round(rounded * 10)) < 1e-6:
        return f"{rounded:.1f}"
    return f"{rounded:.2f}"


def format_settings_summary(settings: dict[str, Any]) -> str:
    """Format compact settings pill text, e.g. '0.3 · K50 · 412'."""
    temp_str = format_temperature_compact(float(settings.get("temperature", 0.3)))
    top_k = int(settings.get("top_k", 50))
    top_k_str = "KAll" if top_k == 0 else f"K{top_k}"
    max_tokens = int(settings.get("max_new_tokens", 412))
    return f"{temp_str} · {top_k_str} · {max_tokens}"


def parse_optional_seed(raw: str | None) -> tuple[int | None, str | None]:
    """Parse optional seed text into (int_or_None, error_message_or_None)."""
    if raw is None:
        return None, None
    cleaned = str(raw).strip()
    if not cleaned:
        return None, None
    try:
        return int(cleaned), None
    except ValueError:
        return None, "Seed must be a whole number (or leave blank for random)."


def extract_top_candidates(
    step: dict[str, Any],
    limit: int = 10,
    show_space_markers: bool = True,
) -> list[dict[str, Any]]:
    """Extract up to `limit` (default 10) top-K candidates sorted by probability descending."""
    token_ids = step.get("top_k_token_ids") or []
    token_texts = step.get("top_k_token_texts") or []
    probs = step.get("top_k_probabilities") or []

    count = min(len(token_ids), len(token_texts), len(probs))
    selected_id = step.get("selected_token_id")
    selected_rank = step.get("selected_token_rank")

    rows: list[dict[str, Any]] = []
    for idx in range(count):
        tid = int(token_ids[idx])
        raw_text = str(token_texts[idx])
        prob = float(probs[idx])
        rows.append(
            {
                "orig_idx": idx,
                "token_id": tid,
                "raw_text": raw_text,
                "display_text": format_token_display(raw_text, show_space_markers=show_space_markers),
                "probability": prob,
                "percent": prob * 100.0,
            }
        )

    # Stable sort descending by probability (ties preserve original order)
    rows.sort(key=lambda item: (-item["probability"], item["orig_idx"]))
    top_rows = rows[: max(0, int(limit))]

    candidates: list[dict[str, Any]] = []
    matched_selected = False
    for rank_idx, row in enumerate(top_rows):
        is_sel = False
        if not matched_selected:
            if selected_id is not None and row["token_id"] == int(selected_id):
                is_sel = True
                matched_selected = True
            elif selected_id is None and selected_rank is not None and row["orig_idx"] == int(selected_rank):
                is_sel = True
                matched_selected = True

        candidates.append(
            {
                "rank": rank_idx + 1,
                "token_id": row["token_id"],
                "raw_text": row["raw_text"],
                "display_text": row["display_text"],
                "probability": row["probability"],
                "percent": row["percent"],
                "is_selected": is_sel,
            }
        )
    return candidates


def escape_markdown_text(text: str) -> str:
    """Escape Markdown special characters in user/model prose so text renders literally."""
    # Escape characters that could inadvertently trigger formatting or directives in Markdown
    specials = ("\\", "`", "*", "_", "{", "}", "[", "]", "(", ")", "#", "+", "-", "!", "|", "<", ">", "~", "$")
    out = text
    for ch in specials:
        out = out.replace(ch, "\\" + ch)
    return out


def format_story_markdown(opening: str, generated_body: str) -> str:
    """Format story prose with bolded opening and literal continuation in Markdown."""
    clean_opening = strip_story_prefix(opening).strip()
    body = generated_body or ""
    if clean_opening:
        safe_open = escape_markdown_text(clean_opening)
        safe_body = escape_markdown_text(body)
        # Preserve explicit newlines as Markdown line breaks
        safe_body = safe_body.replace("\r\n", "\n").replace("\n", "  \n")
        return f"**{safe_open}**{safe_body}"
    safe_body = escape_markdown_text(body.lstrip(" "))
    return safe_body.replace("\r\n", "\n").replace("\n", "  \n")
