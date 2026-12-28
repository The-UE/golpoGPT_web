"""Screen 1 (Empty) & Screen 2 (Active / Streaming) Story page."""

from __future__ import annotations

import time
from typing import Any

import streamlit as st

from components.composer import render_story_composer
from services.api import (
    ApiError,
    build_generation_payload,
    stream_generate,
    stop_generation_safe,
)
from state.session import (
    add_story,
    create_story_record,
    get_current_story,
    get_story_by_id,
    switch_to_page,
)
from utils.formatting import (
    compose_clean_story,
    extract_continuation,
    format_story_markdown,
)


@st.dialog("Copy story")
def _open_copy_dialog(story_text: str) -> None:
    """Native copy dialog using st.code's built-in clipboard button (zero raw HTML)."""
    st.caption("Use the copy icon in the top-right corner of the text block below.")
    st.code(story_text or "", language=None, wrap_lines=True)


def _status_label(status: str) -> str:
    if status == "generating":
        return ":orange[●] Generating…"
    if status == "stopped":
        return "■ Stopped"
    if status == "error":
        return ":red[●] Error"
    return ":green[✓] Finished"


def _render_story_content(
    slot: Any,
    story: dict[str, Any],
    *,
    show_actions: bool,
) -> None:
    """Render story title, status, prose, error banner, meta caption, and actions into a slot."""
    with slot.container(gap="medium"):
        # Title row
        with st.container(
            horizontal=True,
            horizontal_alignment="distribute",
            vertical_alignment="center",
            gap="small",
        ):
            with st.container(key="story_title", width="stretch"):
                st.markdown(f"## {story['title']}")
            with st.container(key="story_status", width="content"):
                st.markdown(_status_label(story["status"]))

        # Error banner (if failed) with working Retry pill
        if story.get("error"):
            with st.container(key="api_error_banner", gap="small"):
                with st.container(key="api_error_text"):
                    st.markdown(story["error"])
                if show_actions:
                    if st.button(
                        "Retry",
                        key=f"retry_story_{story['id']}",
                        icon=":material/refresh:",
                        type="secondary",
                    ):
                        story["status"] = "generating"
                        story["error"] = None
                        story["generated_body"] = ""
                        story["full_story_text"] = story["opening"]
                        story["generated_tokens"] = 0
                        story["tokens_per_second"] = 0.0
                        story["token_probabilities"] = []
                        st.session_state.pending_generation = {"story_id": story["id"]}
                        st.rerun()

        # Story prose (bold opening + generated continuation, never showing Topic:/Story: prefix)
        prose_md = format_story_markdown(story.get("opening", ""), story.get("generated_body", ""))
        if prose_md:
            with st.container(key="story_prose"):
                st.markdown(prose_md)
        elif story["status"] == "generating":
            with st.container(key="story_prose"):
                st.markdown(":grey[Starting story…]")

        # Meta caption
        gen_tokens = int(story.get("generated_tokens") or 0)
        tps = float(story.get("tokens_per_second") or 0.0)
        if gen_tokens > 0 and story["status"] != "generating":
            tps_str = f"{tps:.0f}" if tps >= 10 else f"{tps:.1f}"
            with st.container(key="story_meta"):
                st.markdown(f"{gen_tokens} tokens · {tps_str} tokens/s")

        # Story actions row (only when settled)
        if show_actions and story["status"] != "generating":
            with st.container(key="story_actions", horizontal=True, gap="small"):
                if st.button(
                    "Copy",
                    key=f"act_copy_{story['id']}",
                    icon=":material/content_copy:",
                    type="tertiary",
                    disabled=not bool(story.get("full_story_text")),
                ):
                    _open_copy_dialog(story["full_story_text"])

                if st.button(
                    "Regenerate",
                    key=f"act_regen_{story['id']}",
                    icon=":material/refresh:",
                    type="tertiary",
                ):
                    story["status"] = "generating"
                    story["error"] = None
                    story["generated_body"] = ""
                    story["full_story_text"] = story["opening"]
                    story["generated_tokens"] = 0
                    story["tokens_per_second"] = 0.0
                    story["token_probabilities"] = []
                    story["parameters"] = dict(st.session_state.settings)
                    st.session_state.pending_generation = {"story_id": story["id"]}
                    st.rerun()

                if st.button(
                    "View timeline",
                    key=f"act_timeline_{story['id']}",
                    icon=":material/show_chart:",
                    type="tertiary",
                ):
                    st.session_state.timeline_story_id = story["id"]
                    st.session_state.timeline_step = 0
                    st.session_state.timeline_playing = False
                    switch_to_page("timeline")

                if st.button(
                    "View tokens",
                    key=f"act_tokens_{story['id']}",
                    icon=":material/data_object:",
                    type="tertiary",
                    disabled=not bool(story.get("full_story_text")),
                ):
                    st.session_state.tokens_source = "generated_story"
                    st.session_state.tokens_selected_story_id = story["id"]
                    switch_to_page("tokens")


def _stream_into_slot(slot: Any, story: dict[str, Any]) -> None:
    """Stream tokens from POST /generate into `slot`, preserving partial text & stopping cleanly."""
    payload = build_generation_payload(
        mode=story["mode"],
        opening=story["opening"],
        topic=story["topic"],
        theme=story["theme"],
        style=story["style"],
        settings=st.session_state.settings,
    )

    request_id_holder: list[str] = []

    def _on_request_id(req_id: str) -> None:
        request_id_holder.clear()
        request_id_holder.append(req_id)
        story["request_id"] = req_id
        st.session_state.active_request_id = req_id

    st.session_state.is_generating = True
    story["status"] = "generating"
    story["error"] = None

    with slot.container(gap="medium"):
        with st.container(
            horizontal=True,
            horizontal_alignment="distribute",
            vertical_alignment="center",
            gap="small",
        ):
            with st.container(key="story_title", width="stretch"):
                st.markdown(f"## {story['title']}")
            with st.container(key="story_status", width="content"):
                status_slot = st.empty()
                status_slot.markdown(_status_label("generating"))

        with st.container(key="story_prose"):
            prose_slot = st.empty()
            initial_md = format_story_markdown(story.get("opening", ""), "")
            prose_slot.markdown(initial_md if initial_md else ":grey[Starting story…]")

    chunks: list[str] = []
    collected_probs: list[dict[str, Any]] = []
    token_count = 0
    finished = False
    errored = False
    start_time = time.perf_counter()

    stream_iter = stream_generate(payload, on_request_id=_on_request_id)
    try:
        for event in stream_iter:
            evt_type = event.get("type")

            if evt_type == "start":
                story["prompt"] = str(event.get("prompt") or "")
                if event.get("parameters"):
                    story["parameters"] = dict(event["parameters"])

            elif evt_type == "token":
                is_eos = bool(event.get("is_eos", False))
                token_text = str(event.get("text") or "")
                tok_prob = event.get("token_probability")
                if isinstance(tok_prob, dict):
                    collected_probs.append(tok_prob)
                    story["token_probabilities"] = list(collected_probs)

                if not is_eos and token_text:
                    chunks.append(token_text)
                    token_count += 1
                    story["generated_body"] = "".join(chunks)
                    story["full_story_text"] = compose_clean_story(
                        story["opening"], story["generated_body"]
                    )
                    story["generated_tokens"] = token_count
                    prose_slot.markdown(
                        format_story_markdown(story.get("opening", ""), story["generated_body"])
                    )
                elif is_eos and tok_prob is not None:
                    token_count += 1
                    story["generated_tokens"] = token_count

            elif evt_type == "done":
                finished = True
                prompt_text = str(event.get("prompt") or story.get("prompt") or "")
                story["prompt"] = prompt_text

                # Prefer accumulated non-EOS chunks; fall back to clean continuation from generated_text
                if chunks:
                    body_text = "".join(chunks)
                else:
                    body_text = extract_continuation(
                        str(event.get("generated_text") or ""),
                        prompt_text,
                        story["opening"],
                    )

                story["generated_body"] = body_text
                story["full_story_text"] = compose_clean_story(story["opening"], body_text)
                story["generated_tokens"] = int(event.get("generated_tokens") or token_count)
                story["generation_time_ms"] = float(event.get("generation_time_ms") or 0.0)
                story["tokens_per_second"] = float(event.get("tokens_per_second") or 0.0)

                final_probs = event.get("token_probabilities")
                if isinstance(final_probs, list):
                    story["token_probabilities"] = final_probs
                else:
                    story["token_probabilities"] = list(collected_probs)

                story["status"] = "stopped" if event.get("stopped") else "finished"
                if event.get("parameters"):
                    story["parameters"] = dict(event["parameters"])
                status_slot.markdown(_status_label(story["status"]))
                prose_slot.markdown(
                    format_story_markdown(story.get("opening", ""), story["generated_body"])
                )

    except ApiError as exc:
        errored = True
        story["status"] = "error"
        story["error"] = exc.message

    finally:
        st.session_state.is_generating = False
        st.session_state.active_request_id = None

        if not finished and not errored:
            # Signal backend stop FIRST before closing the HTTP stream so the backend exits cleanly
            req_id = request_id_holder[0] if request_id_holder else story.get("request_id")
            stop_generation_safe(req_id)

            # Briefly drain the stream so the backend finishes its `done` event and releases its lock
            try:
                drain_deadline = time.perf_counter() + 0.8
                for _ in range(4):
                    if time.perf_counter() > drain_deadline:
                        break
                    evt = next(stream_iter, None)
                    if evt is None or evt.get("type") == "done":
                        break
            except Exception:
                pass

            elapsed = max(0.001, time.perf_counter() - start_time)
            story["generated_body"] = "".join(chunks)
            story["full_story_text"] = compose_clean_story(
                story["opening"], story["generated_body"]
            )
            story["generated_tokens"] = token_count
            story["tokens_per_second"] = round(token_count / elapsed, 2) if token_count else 0.0
            story["token_probabilities"] = list(collected_probs)
            story["status"] = "stopped"

        try:
            stream_iter.close()
        except Exception:
            pass

    # Rerun cleanly outside try/finally so RerunException is never misclassified as Stop
    st.rerun()


# ---- Page Execution ----

current_story = get_current_story()
pending_gen = st.session_state.get("pending_generation")

if current_story is None and pending_gen is None:
    # Screen 1: Empty state — vertically centered hero + composer
    with st.container(key="story_empty_hero"):
        hero_slot = st.empty()
        with hero_slot.container(key="story_empty_heading"):
            st.markdown("# How does your story begin?")

        submission = render_story_composer(is_active_story=False, key_prefix="empty")

    if submission is not None:
        new_story = create_story_record(
            mode=submission["mode"],
            opening=submission["opening"],
            topic=submission["topic"],
            theme=submission["theme"],
            style=submission["style"],
        )
        add_story(new_story)
        _stream_into_slot(hero_slot, new_story)

else:
    # Screen 2: Active / Generated state — story_slot FIRST, composer in st.bottom BEFORE streaming
    story_slot = st.empty()

    with st.bottom:
        submission = render_story_composer(is_active_story=True, key_prefix="active")

    if submission is not None:
        new_story = create_story_record(
            mode=submission["mode"],
            opening=submission["opening"],
            topic=submission["topic"],
            theme=submission["theme"],
            style=submission["style"],
        )
        add_story(new_story)
        st.session_state.pending_generation = None
        _stream_into_slot(story_slot, new_story)

    elif pending_gen is not None:
        st.session_state.pending_generation = None
        target_story = get_story_by_id(pending_gen.get("story_id")) or current_story
        if target_story is not None:
            _stream_into_slot(story_slot, target_story)

    elif current_story is not None:
        _render_story_content(story_slot, current_story, show_actions=True)
