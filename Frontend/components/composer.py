"""Reusable Story composer supporting Free opening and Custom story modes."""

from __future__ import annotations

from typing import Any

import streamlit as st

from state.session import switch_to_page
from utils.formatting import format_settings_summary


def render_story_composer(
    *,
    is_active_story: bool,
    key_prefix: str = "main",
) -> dict[str, Any] | None:
    """Render the Story composer and return a submission dict when triggered.

    Returns None when idle, or:
        {"mode": "free"|"custom", "opening": str, "topic": str, "theme": str, "style": str}
    """
    mode: str = st.session_state.composer_mode
    validation_error: str | None = None
    submission: dict[str, Any] | None = None

    # Custom story structured fields appear above the composer box
    if mode == "custom":
        col_topic, col_theme, col_style = st.columns(3, gap="small")
        with col_topic:
            topic_val = st.text_input(
                "Topic",
                value=st.session_state.custom_topic,
                placeholder="Topic: a lost puppy",
                label_visibility="collapsed",
                key=f"{key_prefix}_custom_topic_input",
            )
            st.session_state.custom_topic = topic_val
        with col_theme:
            theme_val = st.text_input(
                "Theme",
                value=st.session_state.custom_theme,
                placeholder="Theme: friendship",
                label_visibility="collapsed",
                key=f"{key_prefix}_custom_theme_input",
            )
            st.session_state.custom_theme = theme_val
        with col_style:
            style_val = st.text_input(
                "Style",
                value=st.session_state.custom_style,
                placeholder="Style: gentle",
                label_visibility="collapsed",
                key=f"{key_prefix}_custom_style_input",
            )
            st.session_state.custom_style = style_val

    # Placeholder text follows the active/empty + free/custom spec
    if is_active_story:
        placeholder = (
            "Opening sentence (optional)…"
            if mode == "custom"
            else "Start a new opening…"
        )
    else:
        placeholder = (
            "Opening sentence (optional): In a quiet village,"
            if mode == "custom"
            else "Opening sentence: In a quiet village,"
        )

    mode_wrap_key = "composer_mode_custom_wrap" if mode == "custom" else "composer_mode_free_wrap"
    with st.container(key=mode_wrap_key, gap=None):
        with st.container(key="story_composer", gap="small"):
            chat_text = st.chat_input(
                placeholder,
                key=f"{key_prefix}_story_chat_input",
                submit_mode="stop",
            )

            # Bottom controls row inside composer surface
            with st.container(
                horizontal=True,
                horizontal_alignment="distribute",
                vertical_alignment="center",
                gap="small",
            ):
                # Left: Free opening | Custom story mode toggles
                with st.container(horizontal=True, gap="small", width="content"):
                    if st.button(
                        "Free opening",
                        key="pill_mode_free",
                        type="secondary" if mode == "free" else "tertiary",
                    ):
                        if mode != "free":
                            st.session_state.composer_mode = "free"
                            st.rerun()
                    if st.button(
                        "Custom story",
                        key="pill_mode_custom",
                        type="secondary" if mode == "custom" else "tertiary",
                    ):
                        if mode != "custom":
                            st.session_state.composer_mode = "custom"
                            st.rerun()

                # Right: clickable settings summary pill + optional Generate pill in Custom mode
                with st.container(horizontal=True, gap="small", width="content"):
                    summary_label = format_settings_summary(st.session_state.settings)
                    if st.button(
                        summary_label,
                        key="pill_settings_summary",
                        type="tertiary",
                        help="Open sampling settings",
                    ):
                        switch_to_page("settings")

                    generate_clicked = False
                    if mode == "custom":
                        generate_clicked = st.button(
                            "Generate",
                            key="pill_generate_custom",
                            type="primary",
                        )

    if chat_text is not None:
        cleaned_opening = chat_text.strip()
        if mode == "free":
            if not cleaned_opening:
                validation_error = "Please enter an opening sentence to start your story."
            else:
                submission = {
                    "mode": "free",
                    "opening": cleaned_opening,
                    "topic": "",
                    "theme": "",
                    "style": "",
                }
        else:
            topic = st.session_state.custom_topic.strip()
            theme = st.session_state.custom_theme.strip()
            style = st.session_state.custom_style.strip()
            if not any([topic, theme, style, cleaned_opening]):
                validation_error = (
                    "Enter at least a Topic, Theme, Style, or Opening sentence to generate."
                )
            else:
                submission = {
                    "mode": "custom",
                    "opening": cleaned_opening,
                    "topic": topic,
                    "theme": theme,
                    "style": style,
                }
    elif mode == "custom" and generate_clicked:
        topic = st.session_state.custom_topic.strip()
        theme = st.session_state.custom_theme.strip()
        style = st.session_state.custom_style.strip()
        if not any([topic, theme, style]):
            validation_error = (
                "Enter at least a Topic, Theme, Style, or Opening sentence to generate."
            )
        else:
            submission = {
                "mode": "custom",
                "opening": "",
                "topic": topic,
                "theme": theme,
                "style": style,
            }

    if validation_error:
        st.caption(validation_error)

    return submission
