"""Screen 6: Settings page for sampling parameters and display options."""

from __future__ import annotations

import streamlit as st

from state.session import DEFAULT_SETTINGS, reset_settings
from utils.formatting import parse_optional_seed

settings = st.session_state.settings

# Sync widget keys before instantiation so there are no value/state conflicts
if "setting_temperature" not in st.session_state:
    st.session_state["setting_temperature"] = float(settings["temperature"])
if "setting_max_new_tokens" not in st.session_state:
    st.session_state["setting_max_new_tokens"] = int(settings["max_new_tokens"])
if "setting_top_k" not in st.session_state:
    st.session_state["setting_top_k"] = int(settings["top_k"])
if "setting_seed_text" not in st.session_state:
    st.session_state["setting_seed_text"] = str(settings.get("seed_text", ""))
if "setting_stop_on_eos" not in st.session_state:
    st.session_state["setting_stop_on_eos"] = bool(settings["stop_on_eos"])
if "setting_return_token_probs" not in st.session_state:
    st.session_state["setting_return_token_probs"] = bool(settings["return_token_probs"])
if "setting_show_space_markers" not in st.session_state:
    st.session_state["setting_show_space_markers"] = bool(settings["show_space_markers"])


def _sync_temperature() -> None:
    st.session_state.settings["temperature"] = float(st.session_state["setting_temperature"])


def _sync_max_tokens() -> None:
    st.session_state.settings["max_new_tokens"] = int(st.session_state["setting_max_new_tokens"])


def _sync_top_k() -> None:
    st.session_state.settings["top_k"] = int(st.session_state["setting_top_k"])


def _sync_seed() -> None:
    raw = str(st.session_state["setting_seed_text"])
    st.session_state.settings["seed_text"] = raw
    parsed, err = parse_optional_seed(raw)
    if err is None:
        st.session_state.settings["seed"] = parsed


def _sync_stop_on_eos() -> None:
    st.session_state.settings["stop_on_eos"] = bool(st.session_state["setting_stop_on_eos"])


def _sync_return_probs() -> None:
    st.session_state.settings["return_token_probs"] = bool(
        st.session_state["setting_return_token_probs"]
    )


def _sync_space_markers() -> None:
    st.session_state.settings["show_space_markers"] = bool(
        st.session_state["setting_show_space_markers"]
    )


# Title row: left heading, right Reset defaults pill
with st.container(
    horizontal=True,
    horizontal_alignment="distribute",
    vertical_alignment="center",
    gap="small",
):
    with st.container(key="page_title", width="content"):
        st.markdown("# Settings")
    st.button(
        "Reset defaults",
        key="settings_reset_btn",
        type="secondary",
        on_click=reset_settings,
    )

# 1. Temperature slider (0.0 to 2.0)
with st.container(gap="xsmall"):
    with st.container(
        horizontal=True,
        horizontal_alignment="distribute",
        vertical_alignment="center",
    ):
        with st.container(key="setting_hdr_lbl_temp", width="content"):
            st.markdown("Temperature (0 to 2)")
        with st.container(key="setting_hdr_val_temp", width="content"):
            st.markdown(f"{float(st.session_state['setting_temperature']):.2f}")

    with st.container(key="setting_slider_temp"):
        st.slider(
            "Temperature (0 to 2)",
            min_value=0.0,
            max_value=2.0,
            step=0.05,
            label_visibility="collapsed",
            key="setting_temperature",
            on_change=_sync_temperature,
        )

# 2. Max new tokens slider (1 to 512)
with st.container(gap="xsmall"):
    with st.container(
        horizontal=True,
        horizontal_alignment="distribute",
        vertical_alignment="center",
    ):
        with st.container(key="setting_hdr_lbl_tokens", width="content"):
            st.markdown("Max new tokens (1 to 512)")
        with st.container(key="setting_hdr_val_tokens", width="content"):
            st.markdown(f"{int(st.session_state['setting_max_new_tokens'])}")

    with st.container(key="setting_slider_tokens"):
        st.slider(
            "Max new tokens (1 to 512)",
            min_value=1,
            max_value=512,
            step=1,
            label_visibility="collapsed",
            key="setting_max_new_tokens",
            on_change=_sync_max_tokens,
        )

# 3. Top-K & Seed 2-column row
col_topk, col_seed = st.columns(2, gap="medium")
with col_topk:
    st.number_input(
        "Top-K (0 = all)",
        min_value=0,
        max_value=8192,
        step=1,
        key="setting_top_k",
        on_change=_sync_top_k,
    )
with col_seed:
    st.text_input(
        "Seed (optional)",
        placeholder="Random",
        key="setting_seed_text",
        on_change=_sync_seed,
    )
    _, seed_error = parse_optional_seed(st.session_state["setting_seed_text"])
    if seed_error:
        st.caption(f":red[{seed_error}]")

# 4. Three hairline checkbox rows (label left, gold checkbox right)
_CHECK_ROWS = (
    ("Stop at end of text", "setting_stop_on_eos", _sync_stop_on_eos),
    ("Record probabilities (for Timeline)", "setting_return_token_probs", _sync_return_probs),
    ("Show space markers (·)", "setting_show_space_markers", _sync_space_markers),
)

with st.container(gap=None):
    for idx, (label, widget_key, callback) in enumerate(_CHECK_ROWS):
        with st.container(
            key=f"setting_check_row_{idx}",
            horizontal=True,
            horizontal_alignment="distribute",
            vertical_alignment="center",
            gap="small",
        ):
            with st.container(key=f"setting_check_lbl_{idx}", width="content"):
                st.markdown(label)
            st.checkbox(
                label,
                label_visibility="collapsed",
                key=widget_key,
                on_change=callback,
            )

# Ensure settings mirror live values even if edited externally
_parsed_seed, _seed_err = parse_optional_seed(st.session_state["setting_seed_text"])
st.session_state.settings.update(
    {
        "temperature": float(st.session_state["setting_temperature"]),
        "max_new_tokens": int(st.session_state["setting_max_new_tokens"]),
        "top_k": int(st.session_state["setting_top_k"]),
        "seed": _parsed_seed if _seed_err is None else st.session_state.settings.get("seed"),
        "seed_text": str(st.session_state["setting_seed_text"]),
        "stop_on_eos": bool(st.session_state["setting_stop_on_eos"]),
        "return_token_probs": bool(st.session_state["setting_return_token_probs"]),
        "show_space_markers": bool(st.session_state["setting_show_space_markers"]),
    }
)
