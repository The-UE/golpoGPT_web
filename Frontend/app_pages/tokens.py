"""Screen 3: Token Visualizer page."""

from __future__ import annotations

import math
from typing import Any

import pandas as pd
import streamlit as st

from components.token_chips import render_token_chips
from services.api import ApiError, tokenize_text
from state.session import get_story_by_id, switch_to_page
from utils.formatting import (
    format_byte_hex_display,
    format_token_display,
    strip_story_prefix,
)

_SAMPLE_TEXT = "Once upon a time, a lost puppy."
_ROWS_PER_PAGE = 100


def _run_tokenize(text: str) -> tuple[dict[str, Any] | None, str | None]:
    """Call POST /tokenize via services/api.py and return (result, error)."""
    try:
        return tokenize_text(text), None
    except ApiError as exc:
        return None, exc.message


# Title
with st.container(key="page_title"):
    st.markdown("# Token Visualizer")

# Source tabs: Your text | Generated story
source_mode: str = st.session_state.tokens_source
with st.container(horizontal=True, gap="small"):
    if st.button(
        "Your text",
        key="tab_tokens_your_text",
        type="secondary" if source_mode == "your_text" else "tertiary",
    ):
        if source_mode != "your_text":
            st.session_state.tokens_source = "your_text"
            st.rerun()

    if st.button(
        "Generated story",
        key="tab_tokens_generated",
        type="secondary" if source_mode == "generated_story" else "tertiary",
    ):
        if source_mode != "generated_story":
            st.session_state.tokens_source = "generated_story"
            st.rerun()

result: dict[str, Any] | None = None
error_msg: str | None = None

if source_mode == "your_text":
    col_in, col_btn = st.columns([4.6, 1.4], gap="small", vertical_alignment="center")
    with col_in:
        entered = st.text_input(
            "Text to tokenize",
            value=st.session_state.tokens_input_text,
            placeholder=_SAMPLE_TEXT,
            max_chars=20000,
            label_visibility="collapsed",
            key="tokens_text_field",
        )
    with col_btn:
        tokenize_clicked = st.button(
            "Tokenize",
            key="tokens_submit_btn",
            type="primary",
            width="stretch",
        )

    text_changed = entered != st.session_state.tokens_input_text
    st.session_state.tokens_input_text = entered

    should_tokenize = tokenize_clicked or (text_changed and entered.strip() != "")
    if should_tokenize:
        text_to_encode = entered if entered else _SAMPLE_TEXT
        if not entered and tokenize_clicked:
            st.session_state.tokens_input_text = _SAMPLE_TEXT
        tok_res, tok_err = _run_tokenize(text_to_encode)
        st.session_state.tokens_result = tok_res
        st.session_state.tokens_error = tok_err
        st.session_state.tokens_last_tokenized_text = text_to_encode
        if not entered and tokenize_clicked:
            st.rerun()

    result = st.session_state.tokens_result
    error_msg = st.session_state.tokens_error

    if error_msg:
        with st.container(key="api_error_banner", gap="small"):
            with st.container(key="api_error_text"):
                st.markdown(error_msg)
            if st.button("Retry", key="tokens_retry_btn", icon=":material/refresh:", type="secondary"):
                retry_text = st.session_state.tokens_last_tokenized_text or _SAMPLE_TEXT
                tok_res, tok_err = _run_tokenize(retry_text)
                st.session_state.tokens_result = tok_res
                st.session_state.tokens_error = tok_err
                st.rerun()
    elif result is None:
        st.caption(
            "Type any English text above and press Enter or click Tokenize — "
            "or click Tokenize right away to inspect the sample sentence."
        )

else:
    stories = st.session_state.get("stories") or []
    if not stories:
        st.caption("No stories generated in this session yet.")
        if st.button("Go to Story", key="tokens_go_story", type="primary"):
            switch_to_page("story")
    else:
        story_ids = [s["id"] for s in stories]
        selected_id = st.session_state.tokens_selected_story_id
        if selected_id not in story_ids:
            selected_id = story_ids[0]
            st.session_state.tokens_selected_story_id = selected_id

        label_map = {s["id"]: s["title"] for s in stories}
        picked_id = st.selectbox(
            "Select story to tokenize",
            options=story_ids,
            index=story_ids.index(selected_id),
            format_func=lambda sid: label_map.get(sid, sid),
            label_visibility="collapsed",
            key="tokens_story_select",
        )
        st.session_state.tokens_selected_story_id = picked_id
        story = get_story_by_id(picked_id)

        if story is not None:
            clean_text = strip_story_prefix(story.get("full_story_text") or "")
            cache: dict[str, tuple[str, dict[str, Any]]] = st.session_state.tokens_story_cache
            cached_entry = cache.get(picked_id)

            if cached_entry and cached_entry[0] == clean_text:
                result = cached_entry[1]
            else:
                tok_res, tok_err = _run_tokenize(clean_text)
                if tok_err:
                    error_msg = tok_err
                elif tok_res is not None:
                    cache[picked_id] = (clean_text, tok_res)
                    result = tok_res

        if error_msg:
            with st.container(key="api_error_banner", gap="small"):
                with st.container(key="api_error_text"):
                    st.markdown(error_msg)
                if st.button(
                    "Retry",
                    key="tokens_story_retry_btn",
                    icon=":material/refresh:",
                    type="secondary",
                ):
                    st.session_state.tokens_story_cache.pop(picked_id, None)
                    st.rerun()

# Render counts, token chips, and hairline token table when result is ready
if result is not None:
    show_markers = bool(st.session_state.settings.get("show_space_markers", True))
    tokens = result.get("tokens") or []

    # Counts row + Space markers toggle
    with st.container(
        horizontal=True,
        horizontal_alignment="distribute",
        vertical_alignment="center",
        gap="small",
    ):
        with st.container(key="tokens_counts", width="content"):
            st.markdown(
                f"{result.get('token_count', len(tokens))} tokens · "
                f"{result.get('char_count', 0)} characters · "
                f"{result.get('byte_count', 0)} bytes"
            )
        toggle_label = "Space markers on" if show_markers else "Space markers off"
        if st.button(
            toggle_label,
            key="tokens_space_toggle",
            type="tertiary",
        ):
            st.session_state.settings["show_space_markers"] = not show_markers
            st.rerun()

    # Colored pastel token chips (rendered via st.html + html.escape)
    render_token_chips(tokens, show_space_markers=show_markers)

    # 4-column hairline token table with pagination for >100 tokens
    if tokens:
        total_tokens = len(tokens)
        num_pages = max(1, math.ceil(total_tokens / _ROWS_PER_PAGE))
        table_slot = st.empty()

        current_page = 1
        if num_pages > 1:
            with st.container(horizontal_alignment="right"):
                current_page = st.pagination(num_pages, key="tokens_table_pagination")

        start_idx = (current_page - 1) * _ROWS_PER_PAGE
        page_slice = tokens[start_idx : start_idx + _ROWS_PER_PAGE]

        table_df = pd.DataFrame(
            {
                "Token": [
                    format_token_display(str(t.get("text", "")), show_space_markers=show_markers)
                    for t in page_slice
                ],
                "ID": [str(t.get("token_id", "")) for t in page_slice],
                "Bytes (hex)": [
                    format_byte_hex_display(str(t.get("byte_hex", "")))
                    for t in page_slice
                ],
                "Special": ["yes" if t.get("is_special") else "no" for t in page_slice],
            }
        )

        with table_slot.container(key="tokens_table"):
            st.table(
                table_df,
                border="horizontal",
                hide_index=True,
                alt=(
                    f"BPE token breakdown showing {len(page_slice)} of {total_tokens} tokens "
                    "with decoded text, vocabulary ID, hex bytes, and special token flag"
                ),
            )
