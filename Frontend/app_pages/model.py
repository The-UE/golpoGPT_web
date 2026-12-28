"""Screen 5: Model Explorer page displaying live /model/info architecture & stats."""

from __future__ import annotations

import streamlit as st

from services.api import (
    clear_health_cache,
    clear_model_info_cache,
    fetch_model_info_cached,
    get_base_url,
)
from utils.formatting import format_param_count

# Title row: left heading, right Refresh pill
with st.container(
    horizontal=True,
    horizontal_alignment="distribute",
    vertical_alignment="center",
    gap="small",
):
    with st.container(key="page_title", width="content"):
        st.markdown("# Model Explorer")
    if st.button("Refresh", key="model_refresh_btn", type="secondary"):
        clear_model_info_cache()
        clear_health_cache()
        st.rerun()

info_res = fetch_model_info_cached(get_base_url())

if not info_res["ok"] or not info_res["data"]:
    with st.container(key="api_error_banner", gap="small"):
        with st.container(key="api_error_text"):
            st.markdown(
                info_res["error"]
                or "Could not load model details from the GolpoGPT backend."
            )
        if st.button(
            "Retry",
            key="model_retry_btn",
            icon=":material/refresh:",
            type="secondary",
        ):
            clear_model_info_cache()
            clear_health_cache()
            st.rerun()
else:
    info = info_res["data"]
    arch = info.get("architecture") or {}

    # 4 Key Figures (responsive grid: 4 cols on desktop, 2x2 on mobile)
    kpis: tuple[tuple[str, str], ...] = (
        ("Parameters", format_param_count(info.get("parameters"))),
        ("Layers", str(arch.get("num_layers", "—"))),
        ("Attention heads", str(arch.get("num_heads", "—"))),
        ("Context tokens", str(info.get("context_len", arch.get("context_len", "—")))),
    )

    with st.grid(4, min_column_width=130, gap="medium"):
        for idx, (label, val) in enumerate(kpis):
            with st.container(key=f"model_kpi_{idx}", gap=None):
                with st.container(key=f"model_kpi_val_{idx}"):
                    st.markdown(val)
                with st.container(key=f"model_kpi_lbl_{idx}"):
                    st.markdown(label)

    st.space("small")

    # 8 Hairline Detail Rows strictly from GET /model/info
    vocab_val = info.get("vocab_size")
    steps_val = info.get("trained_steps")
    val_loss = info.get("best_val_loss")
    load_secs = info.get("load_time_seconds")
    device_val = info.get("device")

    details: tuple[tuple[str, str], ...] = (
        ("Embedding size", str(arch.get("embedding_dim", "—"))),
        ("Vocabulary", f"{int(vocab_val):,}" if vocab_val is not None else "—"),
        (
            "End-of-text ID",
            str(info["end_of_text_id"]) if info.get("end_of_text_id") is not None else "—",
        ),
        (
            "Dropout",
            f"{float(arch['dropout']):g}" if arch.get("dropout") is not None else "—",
        ),
        ("Trained steps", f"{int(steps_val):,}" if steps_val is not None else "—"),
        (
            "Best validation loss",
            f"{float(val_loss):.4f}" if val_loss is not None else "—",
        ),
        ("Device", str(device_val).upper() if device_val else "—"),
        ("Load time", f"{float(load_secs):.2f} s" if load_secs is not None else "—"),
    )

    with st.container(gap=None):
        for idx, (label, val) in enumerate(details):
            with st.container(
                key=f"model_detail_row_{idx}",
                horizontal=True,
                horizontal_alignment="distribute",
                vertical_alignment="center",
                gap="small",
            ):
                with st.container(key=f"model_detail_lbl_{idx}", width="content"):
                    st.markdown(label)
                with st.container(key=f"model_detail_val_{idx}", width="content"):
                    st.markdown(val)
