"""GolpoGPT 24M — Streamlit frontend entrypoint."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

_ICON_PATH = Path(__file__).resolve().parent / "assets" / "icon.svg"

st.set_page_config(
    page_title="GolpoGPT 24M",
    page_icon=str(_ICON_PATH),
    layout="wide",
    initial_sidebar_state="auto",
)

from components.sidebar import render_sidebar  # noqa: E402
from components.styles import inject_styles  # noqa: E402
from state.session import init_state  # noqa: E402

init_state()
inject_styles()

story_page = st.Page(
    "app_pages/story.py",
    title="Story",
    icon=":material/chat_bubble_outline:",
    url_path="story",
    default=True,
    help="Generate stories live from an opening sentence or structured topic, theme, and style.",
)
tokens_page = st.Page(
    "app_pages/tokens.py",
    title="Tokens",
    icon=":material/data_object:",
    url_path="tokens",
    help="Inspect how GolpoGPT's 8,192-vocab byte-level BPE tokenizer encodes text into tokens.",
)
timeline_page = st.Page(
    "app_pages/timeline.py",
    title="Timeline",
    icon=":material/show_chart:",
    url_path="timeline",
    help="Step through every generated token and visualize the Top-10 next-token probabilities.",
)
model_page = st.Page(
    "app_pages/model.py",
    title="Model",
    icon=":material/layers:",
    url_path="model",
    help="Explore GolpoGPT 24M's transformer architecture, vocabulary, and live runtime details.",
)
settings_page = st.Page(
    "app_pages/settings.py",
    title="Settings",
    icon=":material/tune:",
    url_path="settings",
    help="Adjust temperature, max tokens, Top-K sampling, random seed, and display options.",
)

pages_registry = {
    "story": story_page,
    "tokens": tokens_page,
    "timeline": timeline_page,
    "model": model_page,
    "settings": settings_page,
}
st.session_state.pages_registry = pages_registry

active_page = st.navigation(
    [story_page, tokens_page, timeline_page, model_page, settings_page],
    position="hidden",
)

url_to_key = {
    "": "story",
    "story": "story",
    "tokens": "tokens",
    "timeline": "timeline",
    "model": "model",
    "settings": "settings",
}
active_key = url_to_key.get(active_page.url_path, "story")
st.session_state.active_page_key = active_key

render_sidebar(active_key)
active_page.run()
