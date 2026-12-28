"""Screen 4: Prediction Timeline page with Top-10 ECharts SVG probability visualizer."""

from __future__ import annotations

from typing import Any

import streamlit as st

from components.token_chips import render_timeline_token_strip
from state.session import get_stories_with_probs, get_story_by_id, switch_to_page
from utils.formatting import (
    escape_markdown_text,
    extract_top_candidates,
    format_token_display,
)


def _truncate_axis_label(label: str, max_chars: int = 14) -> str:
    """Keep extremely long token labels compact on the Y-axis so bars never get crushed."""
    if len(label) <= max_chars:
        return label
    return label[: max_chars - 1] + "…"


def _build_top10_echarts_spec(candidates: list[dict[str, Any]]) -> dict[str, Any]:
    """Build Apache ECharts 6.1 horizontal bar spec for up to 10 candidate tokens."""
    labels = [_truncate_axis_label(c["display_text"]) for c in candidates]
    pct_labels = [f"{c['percent']:.2f}%" for c in candidates]
    series_data = [
        {
            "value": round(c["percent"], 2),
            "itemStyle": {
                "color": "#FFB627" if c["is_selected"] else "#4A5270",
                "borderRadius": 4,
            },
        }
        for c in candidates
    ]

    return {
        "backgroundColor": "transparent",
        "animationDuration": 200,
        "animationDurationUpdate": 200,
        "tooltip": {
            "trigger": "axis",
            "axisPointer": {"type": "none"},
            "backgroundColor": "#121624",
            "borderColor": "#1C2233",
            "borderWidth": 1,
            "textStyle": {
                "color": "#F5F1E8",
                "fontFamily": "Geist Mono, monospace",
                "fontSize": 13,
            },
            "valueFormatter": "%.2f%%",
        },
        "grid": {
            "left": 4,
            "right": 4,
            "top": 4,
            "bottom": 4,
            "containLabel": True,
            "outerBoundsMode": "none",
        },
        "xAxis": {
            "type": "value",
            "min": 0,
            "max": 100,
            "show": False,
            "splitLine": {"show": False},
        },
        "yAxis": [
            {
                "type": "category",
                "inverse": True,
                "data": labels,
                "axisLine": {"show": False},
                "axisTick": {"show": False},
                "splitLine": {"show": False},
                "axisLabel": {
                    "color": "#F5F1E8",
                    "fontFamily": "Geist Mono, monospace",
                    "fontSize": 13,
                    "align": "right",
                    "margin": 12,
                },
            },
            {
                "type": "category",
                "position": "right",
                "inverse": True,
                "data": pct_labels,
                "axisLine": {"show": False},
                "axisTick": {"show": False},
                "splitLine": {"show": False},
                "axisLabel": {
                    "color": "#9AA0B4",
                    "fontFamily": "Geist Mono, monospace",
                    "fontSize": 13,
                    "align": "left",
                    "margin": 12,
                },
            },
        ],
        "series": [
            {
                "name": "Probability",
                "type": "bar",
                "yAxisIndex": 0,
                "barWidth": 8,
                "showBackground": True,
                "backgroundStyle": {
                    "color": "#121624",
                    "borderRadius": 4,
                },
                "data": series_data,
            }
        ],
    }


def _render_timeline_viewer(story: dict[str, Any], *, auto_advance: bool = False) -> None:
    """Render token strip, playback/speed controls, scrubber, chosen line, and Top-10 bars."""
    steps: list[dict[str, Any]] = story.get("token_probabilities") or []
    total = len(steps)
    if total == 0:
        return

    if auto_advance and st.session_state.timeline_playing:
        if st.session_state.timeline_just_started:
            st.session_state.timeline_just_started = False
        elif st.session_state.timeline_step < total - 1:
            st.session_state.timeline_step += 1
        else:
            st.session_state.timeline_playing = False
            st.rerun(scope="app")

    # Clamp step safely
    step_idx = max(0, min(int(st.session_state.timeline_step), total - 1))
    st.session_state.timeline_step = step_idx
    step = steps[step_idx]

    show_markers = bool(st.session_state.settings.get("show_space_markers", True))
    is_playing = bool(st.session_state.timeline_playing)
    speed = float(st.session_state.timeline_speed)

    # 1. Token strip with active step in gold
    context_text = str(steps[0].get("context_text") or story.get("opening") or "")
    render_timeline_token_strip(
        context_text,
        steps,
        step_idx,
        show_space_markers=show_markers,
    )

    # 2. Playback + Speed row
    with st.container(
        horizontal=True,
        horizontal_alignment="distribute",
        vertical_alignment="center",
        gap="small",
    ):
        # Left playback controls
        with st.container(horizontal=True, gap="small", width="content"):
            play_label = "❚❚ Pause" if is_playing else "▶ Play"
            if st.button(play_label, key="tl_play_pause", type="primary"):
                if is_playing:
                    st.session_state.timeline_playing = False
                else:
                    if step_idx >= total - 1:
                        st.session_state.timeline_step = 0
                    st.session_state.timeline_playing = True
                    st.session_state.timeline_just_started = True
                st.rerun(scope="app")

            if st.button("Restart", key="tl_restart", type="tertiary"):
                st.session_state.timeline_playing = False
                st.session_state.timeline_step = 0
                st.rerun(scope="app")

            if st.button(
                "Previous",
                key="tl_prev",
                type="tertiary",
                disabled=step_idx <= 0,
            ):
                st.session_state.timeline_playing = False
                st.session_state.timeline_step = max(0, step_idx - 1)
                st.rerun(scope="app")

            if st.button(
                "Next",
                key="tl_next",
                type="tertiary",
                disabled=step_idx >= total - 1,
            ):
                st.session_state.timeline_playing = False
                st.session_state.timeline_step = min(total - 1, step_idx + 1)
                st.rerun(scope="app")

        # Right speed pills (0.5×, 1×, 2×)
        with st.container(horizontal=True, gap="small", width="content"):
            for sp_val, sp_lbl in ((0.5, "0.5×"), (1.0, "1×"), (2.0, "2×")):
                is_sp_active = abs(speed - sp_val) < 1e-6
                if st.button(
                    sp_lbl,
                    key=f"speed_{str(sp_val).replace('.', '_')}",
                    type="secondary" if is_sp_active else "tertiary",
                ):
                    if not is_sp_active:
                        st.session_state.timeline_speed = sp_val
                        st.rerun(scope="app")

    # 3. Scrubber progress slider (1..total)
    if total > 1:
        def _on_scrub() -> None:
            new_val = int(st.session_state["timeline_scrubber_slider"]) - 1
            st.session_state.timeline_step = max(0, min(new_val, total - 1))
            st.session_state.timeline_playing = False

        st.session_state["timeline_scrubber_slider"] = step_idx + 1
        with st.container(key="timeline_scrubber"):
            st.slider(
                "Prediction step",
                min_value=1,
                max_value=total,
                step=1,
                label_visibility="collapsed",
                key="timeline_scrubber_slider",
                on_change=_on_scrub,
            )

    # 4. Chosen token line (Step X of N left, token · prob% · Rank #{rank + 1} right)
    chosen_raw = str(step.get("selected_token_text", ""))
    chosen_display = format_token_display(chosen_raw, show_space_markers=show_markers)
    chosen_pct = float(step.get("selected_token_probability", 0.0)) * 100.0
    chosen_rank = int(step.get("selected_token_rank", 0)) + 1

    with st.container(
        horizontal=True,
        horizontal_alignment="distribute",
        vertical_alignment="center",
        gap="small",
    ):
        with st.container(key="timeline_step_label", width="content"):
            st.markdown(f"Step {step_idx + 1} of {total}")
        with st.container(key="timeline_chosen_label", width="content"):
            safe_tok = escape_markdown_text(chosen_display)
            extra_note = " (outside top 10)" if chosen_rank > 10 else ""
            st.markdown(f"{safe_tok} · {chosen_pct:.2f}% · Rank #{chosen_rank}{extra_note}")

    # 5. Candidates label & Top-10 ECharts horizontal probability bars (renderer="svg")
    with st.container(key="timeline_candidates_label"):
        st.markdown("Next-token candidates")

    candidates = extract_top_candidates(step, limit=10, show_space_markers=show_markers)
    if candidates:
        spec = _build_top10_echarts_spec(candidates)
        chart_height = max(100, len(candidates) * 32 + 16)
        with st.container(key="timeline_chart_wrap"):
            st.echarts_chart(
                spec,
                height=chart_height,
                renderer="svg",
                theme="streamlit",
                key="timeline_top10_chart",
                alt=(
                    f"Top {len(candidates)} next-token probability candidates for step {step_idx + 1} of {total}; "
                    f"chosen token {chosen_display} at {chosen_pct:.2f}% (rank #{chosen_rank})"
                ),
            )
    else:
        st.caption("No candidate probabilities recorded for this step.")


@st.fragment(run_every=1.6)
def _playing_viewer_05x(story: dict[str, Any]) -> None:
    _render_timeline_viewer(story, auto_advance=True)


@st.fragment(run_every=0.8)
def _playing_viewer_1x(story: dict[str, Any]) -> None:
    _render_timeline_viewer(story, auto_advance=True)


@st.fragment(run_every=0.4)
def _playing_viewer_2x(story: dict[str, Any]) -> None:
    _render_timeline_viewer(story, auto_advance=True)


# ---- Page Header Row ----

stories_with_probs = get_stories_with_probs()

with st.container(
    horizontal=True,
    horizontal_alignment="distribute",
    vertical_alignment="center",
    gap="small",
):
    with st.container(key="page_title", width="content"):
        st.markdown("# Prediction Timeline")

    selected_story: dict[str, Any] | None = None
    if stories_with_probs:
        prob_ids = [s["id"] for s in stories_with_probs]
        cur_tl_id = st.session_state.timeline_story_id
        if cur_tl_id not in prob_ids:
            cur_tl_id = prob_ids[0]
            st.session_state.timeline_story_id = cur_tl_id
            st.session_state.timeline_step = 0
            st.session_state.timeline_playing = False

        label_map = {s["id"]: s["title"] for s in stories_with_probs}
        with st.container(key="timeline_story_select", width=240):
            picked_id = st.selectbox(
                "Story for timeline",
                options=prob_ids,
                index=prob_ids.index(cur_tl_id),
                format_func=lambda sid: label_map.get(sid, sid),
                label_visibility="collapsed",
                key="timeline_story_dropdown",
            )
        if picked_id != cur_tl_id:
            st.session_state.timeline_story_id = picked_id
            st.session_state.timeline_step = 0
            st.session_state.timeline_playing = False
            st.rerun()

        selected_story = get_story_by_id(picked_id)

if not stories_with_probs or selected_story is None:
    st.markdown(
        "No recorded token probabilities in this session yet. "
        "Enable **Record probabilities (for Timeline)** in Settings and generate a story to inspect every step."
    )
    with st.container(horizontal=True, gap="small"):
        if st.button("Go to Story", key="tl_empty_story", type="primary"):
            switch_to_page("story")
        if st.button("Open Settings", key="tl_empty_settings", type="secondary"):
            switch_to_page("settings")
else:
    if st.session_state.timeline_playing:
        spd = float(st.session_state.timeline_speed)
        if spd <= 0.6:
            _playing_viewer_05x(selected_story)
        elif spd >= 1.8:
            _playing_viewer_2x(selected_story)
        else:
            _playing_viewer_1x(selected_story)
    else:
        _render_timeline_viewer(selected_story, auto_advance=False)
