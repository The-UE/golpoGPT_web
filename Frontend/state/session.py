"""Session-only state initialization and helpers (no auth, cookies, or DB)."""

from __future__ import annotations

import uuid
from typing import Any

import streamlit as st

from utils.formatting import make_story_title

DEFAULT_SETTINGS: dict[str, Any] = {
    "temperature": 0.8,
    "max_new_tokens": 250,
    "top_k": 50,
    "seed": None,
    "seed_text": "",
    "stop_on_eos": True,
    "return_token_probs": True,
    "show_space_markers": True,
}


def init_state() -> None:
    """Initialize all per-session state keys once."""
    if "stories" not in st.session_state:
        st.session_state.stories = []
    if "current_story_id" not in st.session_state:
        st.session_state.current_story_id = None
    if "settings" not in st.session_state:
        st.session_state.settings = dict(DEFAULT_SETTINGS)
    if "composer_mode" not in st.session_state:
        st.session_state.composer_mode = "free"
    if "custom_topic" not in st.session_state:
        st.session_state.custom_topic = ""
    if "custom_theme" not in st.session_state:
        st.session_state.custom_theme = ""
    if "custom_style" not in st.session_state:
        st.session_state.custom_style = ""
    if "pending_generation" not in st.session_state:
        st.session_state.pending_generation = None
    if "active_request_id" not in st.session_state:
        st.session_state.active_request_id = None
    if "is_generating" not in st.session_state:
        st.session_state.is_generating = False

    # Tokens page state
    if "tokens_source" not in st.session_state:
        st.session_state.tokens_source = "your_text"
    if "tokens_input_text" not in st.session_state:
        st.session_state.tokens_input_text = ""
    if "tokens_last_tokenized_text" not in st.session_state:
        st.session_state.tokens_last_tokenized_text = None
    if "tokens_selected_story_id" not in st.session_state:
        st.session_state.tokens_selected_story_id = None
    if "tokens_result" not in st.session_state:
        st.session_state.tokens_result = None
    if "tokens_error" not in st.session_state:
        st.session_state.tokens_error = None
    if "tokens_story_cache" not in st.session_state:
        st.session_state.tokens_story_cache = {}

    # Timeline page state
    if "timeline_story_id" not in st.session_state:
        st.session_state.timeline_story_id = None
    if "timeline_step" not in st.session_state:
        st.session_state.timeline_step = 0
    if "timeline_playing" not in st.session_state:
        st.session_state.timeline_playing = False
    if "timeline_just_started" not in st.session_state:
        st.session_state.timeline_just_started = False
    if "timeline_speed" not in st.session_state:
        st.session_state.timeline_speed = 1.0

    # Navigation registry
    if "active_page_key" not in st.session_state:
        st.session_state.active_page_key = "story"
    if "pages_registry" not in st.session_state:
        st.session_state.pages_registry = {}


def create_story_record(
    *,
    mode: str,
    opening: str = "",
    topic: str = "",
    theme: str = "",
    style: str = "",
    settings_snapshot: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create a fresh session story record before streaming begins."""
    story_id = uuid.uuid4().hex[:12]
    title = make_story_title(opening=opening, topic=topic, theme=theme, style=style)
    return {
        "id": story_id,
        "title": title,
        "mode": mode,
        "topic": topic.strip(),
        "theme": theme.strip(),
        "style": style.strip(),
        "opening": opening.strip(),
        "prompt": "",
        "generated_body": "",
        "full_story_text": opening.strip(),
        "status": "generating",
        "error": None,
        "request_id": None,
        "generated_tokens": 0,
        "tokens_per_second": 0.0,
        "generation_time_ms": 0.0,
        "token_probabilities": [],
        "parameters": dict(settings_snapshot or st.session_state.settings),
    }


def add_story(story: dict[str, Any]) -> None:
    """Insert a new story at the top of the current session history."""
    st.session_state.stories.insert(0, story)
    st.session_state.current_story_id = story["id"]


def get_story_by_id(story_id: str | None) -> dict[str, Any] | None:
    """Return a story from this session by ID, or None if not found."""
    if not story_id:
        return None
    for story in st.session_state.stories:
        if story["id"] == story_id:
            return story
    return None


def get_current_story() -> dict[str, Any] | None:
    """Return the currently selected story in this session."""
    return get_story_by_id(st.session_state.current_story_id)


def get_stories_with_probs() -> list[dict[str, Any]]:
    """Return session stories that have recorded token probabilities."""
    return [
        story
        for story in st.session_state.stories
        if story.get("token_probabilities")
    ]


def reset_settings() -> None:
    """Restore all sampling & display settings to defaults and sync widget keys."""
    st.session_state.settings = dict(DEFAULT_SETTINGS)
    st.session_state["setting_temperature"] = DEFAULT_SETTINGS["temperature"]
    st.session_state["setting_max_new_tokens"] = DEFAULT_SETTINGS["max_new_tokens"]
    st.session_state["setting_top_k"] = DEFAULT_SETTINGS["top_k"]
    st.session_state["setting_seed_text"] = DEFAULT_SETTINGS["seed_text"]
    st.session_state["setting_stop_on_eos"] = DEFAULT_SETTINGS["stop_on_eos"]
    st.session_state["setting_return_token_probs"] = DEFAULT_SETTINGS["return_token_probs"]
    st.session_state["setting_show_space_markers"] = DEFAULT_SETTINGS["show_space_markers"]


def switch_to_page(page_key: str) -> None:
    """Navigate cleanly to a registered st.Page by key."""
    registry = st.session_state.get("pages_registry") or {}
    target = registry.get(page_key)
    if target is not None:
        st.switch_page(target)
