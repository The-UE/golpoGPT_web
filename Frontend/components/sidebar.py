"""Custom 232px sidebar with logo, + New story, nav, session history, settings, and health."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from services.api import fetch_health_cached, get_base_url
from state.session import switch_to_page

_ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
_LOGO_DARK = _ASSETS_DIR / "logo_dark.svg"

_NAV_ITEMS: tuple[tuple[str, str, str], ...] = (
    ("story", "Story", ":material/chat_bubble_outline:"),
    ("tokens", "Tokens", ":material/data_object:"),
    ("timeline", "Timeline", ":material/show_chart:"),
    ("model", "Model", ":material/layers:"),
)


def _format_status_markdown() -> str:
    """Format live backend health as native colored Markdown (no st.html)."""
    health_res = fetch_health_cached(get_base_url())
    if not health_res["ok"] or not health_res["data"]:
        return ":red[●] Offline"

    data = health_res["data"]
    if not data.get("model_loaded", False):
        return ":orange[●] Model not loaded"

    device = str(data.get("device") or "CPU").upper()
    return f":green[●] Online · {device}"


def render_sidebar(active_page_key: str) -> None:
    """Render the full GolpoGPT navigation sidebar."""
    with st.sidebar:
        with st.container(key="sb_root"):
            # 1. Logo
            with st.container(key="sb_logo"):
                st.image(str(_LOGO_DARK), width=190, alt="GolpoGPT")

            # 2. Primary gold + New story pill
            if st.button(
                "+ New story",
                key="sb_new_story",
                type="primary",
                width="stretch",
            ):
                st.session_state.current_story_id = None
                st.session_state.pending_generation = None
                if active_page_key != "story":
                    switch_to_page("story")
                else:
                    st.rerun()

            # 3. Four main navigation rows
            with st.container(key="sb_nav_group", gap=None):
                for page_key, label, icon in _NAV_ITEMS:
                    is_active = active_page_key == page_key
                    if st.button(
                        label,
                        key=f"sb_nav_{page_key}",
                        icon=icon,
                        type="secondary" if is_active else "tertiary",
                        width="stretch",
                    ):
                        if not is_active:
                            switch_to_page(page_key)

            # 4. Session-only story history
            with st.container(key="sb_section_label"):
                st.markdown("This session")

            stories = st.session_state.get("stories") or []
            if stories:
                current_story_id = st.session_state.get("current_story_id")
                with st.container(key="sb_session_list", gap=None):
                    for story in stories:
                        sid = story["id"]
                        is_selected = (
                            active_page_key == "story" and current_story_id == sid
                        )
                        if st.button(
                            story["title"],
                            key=f"sb_story_{sid}",
                            type="secondary" if is_selected else "tertiary",
                            width="stretch",
                            wrap=False,
                        ):
                            st.session_state.current_story_id = sid
                            st.session_state.pending_generation = None
                            if active_page_key != "story":
                                switch_to_page("story")
                            else:
                                st.rerun()

            # 5. Bottom-pinned Settings + live status indicator
            with st.container(key="sb_footer", gap=None):
                is_settings_active = active_page_key == "settings"
                if st.button(
                    "Settings",
                    key="sb_nav_settings",
                    icon=":material/tune:",
                    type="secondary" if is_settings_active else "tertiary",
                    width="stretch",
                ):
                    if not is_settings_active:
                        switch_to_page("settings")

                with st.container(key="sb_status"):
                    st.markdown(_format_status_markdown())
