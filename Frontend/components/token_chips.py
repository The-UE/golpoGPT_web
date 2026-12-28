"""Token chip rendering via st.html() with mandatory html.escape() sanitization."""

from __future__ import annotations

from typing import Any

import streamlit as st

from utils.formatting import (
    TOKEN_CHIP_COLORS,
    escape_text,
    format_token_display,
    strip_story_prefix,
)


def build_token_chips_html(
    tokens: list[dict[str, Any]],
    *,
    show_space_markers: bool = True,
) -> str:
    """Build sanitized HTML markup for the Token Visualizer chip grid."""
    if not tokens:
        return (
            '<div style="color:#9AA0B4;font-family:\'Geist\',sans-serif;font-size:14px;">'
            "No tokens to display."
            "</div>"
        )

    parts: list[str] = [
        '<div role="list" aria-label="Encoded BPE tokens" '
        'style="display:flex;flex-wrap:wrap;gap:6px;align-items:flex-start;width:100%;">'
    ]
    for idx, tok in enumerate(tokens):
        raw_text = str(tok.get("text", ""))
        display = escape_text(format_token_display(raw_text, show_space_markers=show_space_markers))
        color = TOKEN_CHIP_COLORS[idx % len(TOKEN_CHIP_COLORS)]
        is_special = bool(tok.get("is_special", False))
        token_id = escape_text(str(tok.get("token_id", "")))
        byte_len = escape_text(str(tok.get("byte_length", "")))
        tooltip = f"Token #{idx} · ID {token_id} · {byte_len}B"
        border_css = "border:1px solid #1C2233;" if is_special else "border:1px solid transparent;"

        parts.append(
            f'<span role="listitem" title="{tooltip}" '
            f'style="display:inline-flex;align-items:center;'
            f"background:#121624;color:{color};{border_css}"
            f"font-family:'Geist Mono',monospace;font-size:15px;line-height:1.35;"
            f'padding:6px 8px;border-radius:6px;white-space:pre-wrap;word-break:break-word;">'
            f"{display}</span>"
        )
    parts.append("</div>")
    return "".join(parts)


def render_token_chips(
    tokens: list[dict[str, Any]],
    *,
    show_space_markers: bool = True,
) -> None:
    """Render BPE token chips on the Token Visualizer screen."""
    st.html(build_token_chips_html(tokens, show_space_markers=show_space_markers))


def build_timeline_strip_html(
    context_text: str,
    steps: list[dict[str, Any]],
    current_idx: int,
    *,
    show_space_markers: bool = True,
    max_visible_tokens: int = 32,
) -> str:
    """Build sanitized HTML markup for the Prediction Timeline token strip."""
    clean_opening = strip_story_prefix(context_text or "").strip()
    clamped_idx = max(0, min(current_idx, len(steps) - 1)) if steps else -1

    start_idx = max(0, clamped_idx - max_visible_tokens + 1) if clamped_idx >= 0 else 0
    has_earlier_tokens = start_idx > 0

    parts: list[str] = [
        '<div style="max-height:112px;overflow-y:auto;display:flex;flex-direction:column-reverse;'
        'padding-right:4px;box-sizing:border-box;">'
        '<div role="list" aria-label="Generated story tokens up to active step" '
        'style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;width:100%;">'
    ]

    if has_earlier_tokens:
        parts.append(
            '<span role="listitem" title="Earlier tokens omitted to keep active step in view" '
            'style="display:inline-flex;align-items:center;'
            "background:#121624;color:#9AA0B4;font-family:'Geist Mono',monospace;"
            'font-size:14px;line-height:1.35;padding:6px 8px;border-radius:6px;">…</span>'
        )
    elif clean_opening:
        opening_view = (
            "…" + clean_opening[-139:].lstrip()
            if len(clean_opening) > 140
            else clean_opening
        )
        safe_opening = escape_text(opening_view)
        parts.append(
            '<span role="listitem" '
            'style="display:inline-flex;align-items:center;'
            "color:#9AA0B4;font-family:'Geist',sans-serif;font-size:15px;line-height:1.5;"
            'padding:4px 6px 4px 0;word-break:break-word;">'
            f"{safe_opening}</span>"
        )

    for idx in range(start_idx, clamped_idx + 1):
        step = steps[idx]
        raw_text = str(step.get("selected_token_text", ""))
        display = escape_text(format_token_display(raw_text, show_space_markers=show_space_markers))
        prob = float(step.get("selected_token_probability", 0.0)) * 100.0
        rank = int(step.get("selected_token_rank", 0)) + 1
        tooltip = escape_text(f"Step {idx + 1} · {prob:.2f}% · Rank #{rank}")

        if idx == clamped_idx:
            chip_style = (
                "background:#FFB627;color:#14213D;font-weight:600;"
                "box-shadow:0 0 0 1px rgba(255,182,39,0.4);"
            )
            aria_current = ' aria-current="step"'
        else:
            color = TOKEN_CHIP_COLORS[idx % len(TOKEN_CHIP_COLORS)]
            chip_style = f"background:#121624;color:{color};font-weight:400;"
            aria_current = ""

        parts.append(
            f'<span role="listitem"{aria_current} title="{tooltip}" '
            f'style="display:inline-flex;align-items:center;{chip_style}'
            f"font-family:'Geist Mono',monospace;font-size:15px;line-height:1.35;"
            f'padding:6px 8px;border-radius:6px;white-space:pre-wrap;word-break:break-word;">'
            f"{display}</span>"
        )

    parts.append("</div></div>")
    return "".join(parts)


def render_timeline_token_strip(
    context_text: str,
    steps: list[dict[str, Any]],
    current_idx: int,
    *,
    show_space_markers: bool = True,
) -> None:
    """Render the Prediction Timeline token strip with the active step highlighted in gold."""
    st.html(
        build_timeline_strip_html(
            context_text,
            steps,
            current_idx,
            show_space_markers=show_space_markers,
        )
    )
