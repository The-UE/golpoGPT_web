"""Global CSS styling injected via st.html()."""

from __future__ import annotations

import streamlit as st

_GLOBAL_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Baloo+Da+2:wght@500;600;700&family=Geist:wght@400;500;600&family=Geist+Mono:wght@400;500;600&display=swap');

:root {
    --golpo-bg: #0B0E17;
    --golpo-sidebar: #080A11;
    --golpo-surface: #121624;
    --golpo-line: #1C2233;
    --golpo-text: #F5F1E8;
    --golpo-muted: #9AA0B4;
    --golpo-gold: #FFB627;
    --golpo-on-gold: #14213D;
    --golpo-success: #4ADE9A;
    --golpo-bar-dim: #4A5270;
}

/* ---- Base Canvas & Typography ---- */
html, body, .stApp, [data-testid="stAppViewContainer"] {
    background-color: var(--golpo-bg) !important;
    color: var(--golpo-text) !important;
    font-family: 'Geist', -apple-system, BlinkMacSystemFont, sans-serif !important;
    overflow-x: hidden;
}

h1, h2, h3, .golpo-heading {
    font-family: 'Baloo Da 2', sans-serif !important;
    color: var(--golpo-text) !important;
    letter-spacing: -0.01em;
}

code, pre, .golpo-mono {
    font-family: 'Geist Mono', monospace !important;
}

/* ---- Hide Residual Hover Chrome & Right-Side Toolbar Only (keep stExpandSidebarButton!) ---- */
#MainMenu,
footer,
[data-testid="stToolbarActions"],
[data-testid="stAppDeployButton"],
[data-testid="stMainMenu"],
[data-testid="stDecoration"],
[data-testid="stStatusWidget"],
[data-testid="stHeaderActionElements"],
[data-testid="StyledFullScreenButton"] {
    display: none !important;
    visibility: hidden !important;
}

[data-testid="stHeader"],
[data-testid="stToolbar"] {
    background: transparent !important;
    pointer-events: none !important;
    height: 48px !important;
    min-height: 48px !important;
}

[data-testid="stExpandSidebarButton"],
[data-testid="stExpandSidebarButton"] button,
[data-testid="collapsedControl"],
[data-testid="collapsedControl"] button {
    pointer-events: auto !important;
    display: inline-flex !important;
    visibility: visible !important;
    opacity: 1 !important;
    color: var(--golpo-muted) !important;
    background-color: rgba(18, 22, 36, 0.88) !important;
    border: none !important;
    border-radius: 10px !important;
}

[data-testid="stExpandSidebarButton"]:hover,
[data-testid="stExpandSidebarButton"] button:hover,
[data-testid="collapsedControl"]:hover {
    color: var(--golpo-text) !important;
    background-color: var(--golpo-surface) !important;
}

/* ---- Main Centered 720px Content Column ---- */
[data-testid="stMainBlockContainer"],
.main .block-container {
    max-width: 768px !important;
    width: 100% !important;
    margin-left: auto !important;
    margin-right: auto !important;
    padding: 40px 24px 48px 24px !important;
}

/* Clean bottom clearance on Screen 2 (Active Story); sticky stBottom reserves its own flow height */
.stApp:has([data-testid="stBottom"]) [data-testid="stMainBlockContainer"],
.stApp:has([data-testid="stBottom"]) .main .block-container {
    padding-bottom: 40px !important;
}

/* Sticky opaque stBottom with soft fade strictly above the composer */
[data-testid="stBottom"] {
    background: var(--golpo-bg) !important;
    border-top: none !important;
    position: sticky !important;
    bottom: 0 !important;
    z-index: 99 !important;
}

[data-testid="stBottom"]::before {
    content: "";
    position: absolute;
    left: 0;
    right: 0;
    top: -28px;
    height: 28px;
    pointer-events: none;
    background: linear-gradient(180deg, rgba(11, 14, 23, 0) 0%, #0B0E17 100%);
}

[data-testid="stBottom"] > div,
[data-testid="stBottomBlockContainer"] {
    background: var(--golpo-bg) !important;
    max-width: 768px !important;
    width: 100% !important;
    margin-left: auto !important;
    margin-right: auto !important;
    padding: 8px 24px 16px 24px !important;
}

/* ---- Sidebar (Exact 232px Width, Bottom-Pinned Footer, Left-Aligned Rows) ---- */
section[data-testid="stSidebar"] {
    background-color: var(--golpo-sidebar) !important;
    border-right: none !important;
}

section[data-testid="stSidebar"][data-collapsed="false"],
section[data-testid="stSidebar"]:not([data-collapsed="true"]) {
    width: 232px !important;
    min-width: 232px !important;
    max-width: 232px !important;
}

[data-testid="stSidebarHeader"] {
    position: absolute !important;
    top: 8px !important;
    right: 6px !important;
    padding: 0 !important;
    margin: 0 !important;
    height: auto !important;
    min-height: 0 !important;
    z-index: 20 !important;
    background: transparent !important;
}

/* Desktop >= 960px: hide collapse button to match clean PDF chrome */
@media (min-width: 960px) {
    [data-testid="stSidebarCollapseButton"] {
        display: none !important;
    }
}

/* Tablet & Mobile <= 959px: show crisp touch-friendly collapse button */
@media (max-width: 959px) {
    [data-testid="stSidebarCollapseButton"],
    [data-testid="stSidebarCollapseButton"] button {
        display: inline-flex !important;
        visibility: visible !important;
        opacity: 1 !important;
        pointer-events: auto !important;
        color: var(--golpo-muted) !important;
        background-color: rgba(18, 22, 36, 0.75) !important;
        border-radius: 8px !important;
    }

    [data-testid="stSidebarCollapseButton"] button:hover {
        color: var(--golpo-text) !important;
        background-color: var(--golpo-surface) !important;
    }
}

[data-testid="stSidebarContent"] {
    padding: 16px 12px !important;
    display: flex !important;
    flex-direction: column !important;
    height: 100vh !important;
    min-height: 100vh !important;
    background-color: var(--golpo-sidebar) !important;
    box-sizing: border-box !important;
}

[data-testid="stSidebarUserContent"] {
    flex: 1 1 auto !important;
    display: flex !important;
    flex-direction: column !important;
    padding: 0 !important;
    min-height: calc(100vh - 32px) !important;
}

[data-testid="stSidebarUserContent"] > div,
[data-testid="stSidebarUserContent"] > div > [data-testid="stVerticalBlock"] {
    flex: 1 1 auto !important;
    display: flex !important;
    flex-direction: column !important;
    min-height: calc(100vh - 32px) !important;
}

.st-key-sb_root {
    flex: 1 1 auto !important;
    display: flex !important;
    flex-direction: column !important;
    min-height: calc(100vh - 32px) !important;
    gap: 10px !important;
}

/* Push footer wrapper (stLayoutWrapper wrapping .st-key-sb_footer) to bottom of sidebar */
.st-key-sb_root > [data-testid="stLayoutWrapper"]:has(.st-key-sb_footer),
.st-key-sb_root > :has(.st-key-sb_footer),
.st-key-sb_root > [data-testid="stLayoutWrapper"]:last-child {
    margin-top: auto !important;
}

.st-key-sb_logo {
    padding: 2px 4px 6px 4px !important;
}

[data-testid="stSidebar"] button[aria-label*="Fullscreen"],
[data-testid="stSidebar"] [data-testid="stElementToolbar"],
.st-key-sb_logo [data-testid="stElementToolbar"],
.st-key-sb_logo button {
    display: none !important;
}

/* Gold + New story button stays centered */
.st-key-sb_new_story button {
    height: 40px !important;
    min-height: 40px !important;
    border-radius: 999px !important;
    background-color: var(--golpo-gold) !important;
    color: var(--golpo-on-gold) !important;
    font-weight: 600 !important;
    font-size: 14px !important;
    border: none !important;
    justify-content: center !important;
    padding: 0 16px !important;
}

.st-key-sb_new_story button > div {
    justify-content: center !important;
}

.st-key-sb_new_story button:hover {
    background-color: #FFC64D !important;
    color: var(--golpo-on-gold) !important;
}

.st-key-sb_nav_group {
    gap: 2px !important;
}

.st-key-sb_session_list {
    gap: 2px !important;
    max-height: calc(100vh - 380px) !important;
    overflow-y: auto !important;
}

/* Strictly LEFT-align all sidebar nav rows, Settings row, and This session story rows */
[data-testid="stSidebar"] [class*="st-key-sb_nav_"] button,
[data-testid="stSidebar"] [class*="st-key-sb_nav_"] button > div,
[data-testid="stSidebar"] .st-key-sb_footer button,
[data-testid="stSidebar"] .st-key-sb_footer button > div,
[data-testid="stSidebar"] [class*="st-key-sb_story_"] button,
[data-testid="stSidebar"] [class*="st-key-sb_story_"] button > div {
    justify-content: flex-start !important;
    text-align: left !important;
    width: 100% !important;
}

[data-testid="stSidebar"] [class*="st-key-sb_nav_"] button,
[data-testid="stSidebar"] .st-key-sb_footer button {
    padding: 8px 12px !important;
    min-height: 36px !important;
    height: 36px !important;
    border-radius: 8px !important;
    border: none !important;
    font-size: 14px !important;
    font-weight: 500 !important;
    box-shadow: none !important;
}

[data-testid="stSidebar"] [class*="st-key-sb_nav_"] button[kind="secondary"],
[data-testid="stSidebar"] [class*="st-key-sb_nav_"] button[data-testid="stBaseButton-secondary"],
[data-testid="stSidebar"] .st-key-sb_footer button[kind="secondary"],
[data-testid="stSidebar"] .st-key-sb_footer button[data-testid="stBaseButton-secondary"] {
    background-color: var(--golpo-surface) !important;
    color: var(--golpo-text) !important;
}

[data-testid="stSidebar"] [class*="st-key-sb_nav_"] button[kind="tertiary"],
[data-testid="stSidebar"] [class*="st-key-sb_nav_"] button[data-testid="stBaseButton-tertiary"],
[data-testid="stSidebar"] .st-key-sb_footer button[kind="tertiary"],
[data-testid="stSidebar"] .st-key-sb_footer button[data-testid="stBaseButton-tertiary"] {
    background-color: transparent !important;
    color: var(--golpo-muted) !important;
}

[data-testid="stSidebar"] [class*="st-key-sb_nav_"] button[kind="tertiary"]:hover,
[data-testid="stSidebar"] [class*="st-key-sb_nav_"] button[data-testid="stBaseButton-tertiary"]:hover,
[data-testid="stSidebar"] .st-key-sb_footer button[kind="tertiary"]:hover,
[data-testid="stSidebar"] .st-key-sb_footer button[data-testid="stBaseButton-tertiary"]:hover {
    background-color: rgba(18, 22, 36, 0.65) !important;
    color: var(--golpo-text) !important;
}

.st-key-sb_section_label p {
    font-size: 12px !important;
    font-weight: 500 !important;
    color: var(--golpo-muted) !important;
    padding: 8px 12px 2px 12px !important;
    margin: 0 !important;
    letter-spacing: 0.01em;
}

[data-testid="stSidebar"] [class*="st-key-sb_story_"] button {
    padding: 6px 12px !important;
    min-height: 32px !important;
    height: 32px !important;
    border-radius: 8px !important;
    border: none !important;
    font-size: 13px !important;
    font-weight: 400 !important;
    box-shadow: none !important;
}

[data-testid="stSidebar"] [class*="st-key-sb_story_"] button > div,
[data-testid="stSidebar"] [class*="st-key-sb_story_"] button [data-testid="stMarkdownContainer"] {
    min-width: 0 !important;
    overflow: hidden !important;
    width: 100% !important;
    text-align: left !important;
}

[data-testid="stSidebar"] [class*="st-key-sb_story_"] button p {
    overflow: hidden !important;
    text-overflow: ellipsis !important;
    white-space: nowrap !important;
    text-align: left !important;
    width: 100% !important;
    margin: 0 !important;
}

[data-testid="stSidebar"] [class*="st-key-sb_story_"] button[kind="secondary"],
[data-testid="stSidebar"] [class*="st-key-sb_story_"] button[data-testid="stBaseButton-secondary"] {
    background-color: var(--golpo-surface) !important;
    color: var(--golpo-text) !important;
}

[data-testid="stSidebar"] [class*="st-key-sb_story_"] button[kind="tertiary"],
[data-testid="stSidebar"] [class*="st-key-sb_story_"] button[data-testid="stBaseButton-tertiary"] {
    background-color: transparent !important;
    color: var(--golpo-muted) !important;
}

[data-testid="stSidebar"] [class*="st-key-sb_story_"] button[kind="tertiary"]:hover,
[data-testid="stSidebar"] [class*="st-key-sb_story_"] button[data-testid="stBaseButton-tertiary"]:hover {
    background-color: rgba(18, 22, 36, 0.65) !important;
    color: var(--golpo-text) !important;
}

.st-key-sb_footer {
    padding-top: 12px !important;
    gap: 6px !important;
}

.st-key-sb_status p {
    font-size: 12px !important;
    color: var(--golpo-muted) !important;
    padding: 4px 12px 0 12px !important;
    margin: 0 !important;
    display: flex;
    align-items: center;
    gap: 6px;
}

/* ---- Global Pill & Action Buttons ---- */
button[kind="primary"],
button[data-testid="stBaseButton-primary"],
button[data-testid="stBaseButton-primaryFormSubmit"] {
    background-color: var(--golpo-gold) !important;
    color: var(--golpo-on-gold) !important;
    border: none !important;
    border-radius: 999px !important;
    font-weight: 600 !important;
    min-height: 40px !important;
    padding: 0 18px !important;
    box-shadow: none !important;
}

button[kind="primary"] *,
button[data-testid="stBaseButton-primary"] *,
button[data-testid="stBaseButton-primaryFormSubmit"] * {
    color: var(--golpo-on-gold) !important;
    fill: var(--golpo-on-gold) !important;
}

button[kind="primary"]:hover,
button[data-testid="stBaseButton-primary"]:hover,
button[data-testid="stBaseButton-primaryFormSubmit"]:hover {
    background-color: #FFC64D !important;
    color: var(--golpo-on-gold) !important;
}

.stApp [data-testid="stMain"] button[kind="secondary"],
.stApp [data-testid="stMain"] button[data-testid="stBaseButton-secondary"],
.stApp [data-testid="stBottom"] button[kind="secondary"],
.stApp [data-testid="stBottom"] button[data-testid="stBaseButton-secondary"] {
    background-color: var(--golpo-surface) !important;
    color: var(--golpo-text) !important;
    border: none !important;
    border-radius: 999px !important;
    font-weight: 500 !important;
    min-height: 40px !important;
    height: 40px !important;
    padding: 0 16px !important;
    box-shadow: none !important;
}

.stApp [data-testid="stMain"] button[kind="secondary"]:hover,
.stApp [data-testid="stMain"] button[data-testid="stBaseButton-secondary"]:hover,
.stApp [data-testid="stBottom"] button[kind="secondary"]:hover,
.stApp [data-testid="stBottom"] button[data-testid="stBaseButton-secondary"]:hover {
    background-color: var(--golpo-line) !important;
    color: var(--golpo-text) !important;
}

.stApp [data-testid="stMain"] button[kind="tertiary"],
.stApp [data-testid="stMain"] button[data-testid="stBaseButton-tertiary"],
.stApp [data-testid="stBottom"] button[kind="tertiary"],
.stApp [data-testid="stBottom"] button[data-testid="stBaseButton-tertiary"] {
    background-color: transparent !important;
    color: var(--golpo-muted) !important;
    border: none !important;
    border-radius: 999px !important;
    font-weight: 500 !important;
    min-height: 36px !important;
    padding: 0 14px !important;
    box-shadow: none !important;
}

.stApp [data-testid="stMain"] button[kind="tertiary"]:hover,
.stApp [data-testid="stMain"] button[data-testid="stBaseButton-tertiary"]:hover,
.stApp [data-testid="stBottom"] button[kind="tertiary"]:hover,
.stApp [data-testid="stBottom"] button[data-testid="stBaseButton-tertiary"]:hover {
    background-color: var(--golpo-surface) !important;
    color: var(--golpo-text) !important;
}

/* Uniform 32px compact pills across BOTH main canvas AND stBottom (higher specificity!) */
.stApp [data-testid="stMain"] [class*="st-key-pill_"] button,
.stApp [data-testid="stBottom"] [class*="st-key-pill_"] button,
.stApp [data-testid="stMain"] [class*="st-key-tab_"] button,
.stApp [data-testid="stMain"] [class*="st-key-speed_"] button {
    min-height: 32px !important;
    height: 32px !important;
    padding: 0 14px !important;
    font-size: 13px !important;
    border-radius: 999px !important;
    border: none !important;
}

/* Active composer mode pills (#1C2233 inside #121624 composer surface) */
.stApp [data-testid="stMain"] [class*="st-key-pill_mode_"] button[kind="secondary"],
.stApp [data-testid="stMain"] [class*="st-key-pill_mode_"] button[data-testid="stBaseButton-secondary"],
.stApp [data-testid="stBottom"] [class*="st-key-pill_mode_"] button[kind="secondary"],
.stApp [data-testid="stBottom"] [class*="st-key-pill_mode_"] button[data-testid="stBaseButton-secondary"] {
    background-color: var(--golpo-line) !important;
    color: var(--golpo-text) !important;
}

.stApp .st-key-story_composer button[kind="tertiary"]:hover,
.stApp .st-key-story_composer button[data-testid="stBaseButton-tertiary"]:hover {
    background-color: rgba(28, 34, 51, 0.7) !important;
    color: var(--golpo-text) !important;
}

/* Active dark-canvas tabs & speed pills (#121624 on #0B0E17 canvas) */
.stApp [data-testid="stMain"] [class*="st-key-tab_"] button[kind="secondary"],
.stApp [data-testid="stMain"] [class*="st-key-tab_"] button[data-testid="stBaseButton-secondary"],
.stApp [data-testid="stMain"] [class*="st-key-speed_"] button[kind="secondary"],
.stApp [data-testid="stMain"] [class*="st-key-speed_"] button[data-testid="stBaseButton-secondary"] {
    background-color: var(--golpo-surface) !important;
    color: var(--golpo-text) !important;
}

.stApp [data-testid="stMain"] .st-key-pill_settings_summary button,
.stApp [data-testid="stBottom"] .st-key-pill_settings_summary button {
    font-family: 'Geist Mono', monospace !important;
    font-size: 12px !important;
    color: var(--golpo-muted) !important;
    padding: 0 10px !important;
}

.stApp [data-testid="stMain"] .st-key-pill_settings_summary button:hover,
.stApp [data-testid="stBottom"] .st-key-pill_settings_summary button:hover {
    background-color: var(--golpo-line) !important;
    color: var(--golpo-text) !important;
}

.stApp [data-testid="stMain"] .st-key-pill_generate_custom button,
.stApp [data-testid="stBottom"] .st-key-pill_generate_custom button {
    min-height: 32px !important;
    height: 32px !important;
    padding: 0 16px !important;
    font-size: 13px !important;
}

/* ---- Zero Heading Padding for Perfect Vertical Centering with Header Controls ---- */
.st-key-page_title [data-testid="stHeadingWithActionElements"],
.st-key-page_title [data-testid="stMarkdownContainer"],
.st-key-story_title [data-testid="stHeadingWithActionElements"],
.st-key-story_title [data-testid="stMarkdownContainer"],
.st-key-story_empty_heading [data-testid="stHeadingWithActionElements"],
.st-key-story_empty_heading [data-testid="stMarkdownContainer"],
.st-key-tokens_counts [data-testid="stMarkdownContainer"],
[class*="st-key-setting_check_lbl_"] [data-testid="stMarkdownContainer"] {
    padding: 0 !important;
    margin: 0 !important;
}

.st-key-page_title h1,
.st-key-page_title h2,
.st-key-page_title p {
    font-family: 'Baloo Da 2', sans-serif !important;
    font-size: 28px !important;
    font-weight: 600 !important;
    line-height: 1.2 !important;
    color: var(--golpo-text) !important;
    padding: 0 !important;
    margin: 0 !important;
}

/* ---- Story Screen 1 (Empty Hero) & Screen 2 (Active Story) ---- */
.st-key-story_empty_hero {
    min-height: calc(100vh - 110px) !important;
    display: flex !important;
    flex-direction: column !important;
    justify-content: center !important;
    gap: 20px !important;
}

.st-key-story_empty_heading p,
.st-key-story_empty_heading h1 {
    font-family: 'Baloo Da 2', sans-serif !important;
    font-size: 32px !important;
    font-weight: 600 !important;
    line-height: 1.2 !important;
    color: var(--golpo-text) !important;
    padding: 0 !important;
    margin: 0 0 4px 0 !important;
}

.st-key-story_title h2,
.st-key-story_title p {
    font-family: 'Baloo Da 2', sans-serif !important;
    font-size: 24px !important;
    font-weight: 600 !important;
    line-height: 1.25 !important;
    color: var(--golpo-text) !important;
    padding: 0 !important;
    margin: 0 !important;
}

.st-key-story_status p {
    font-size: 13px !important;
    font-weight: 500 !important;
    color: var(--golpo-muted) !important;
    margin: 0 !important;
    white-space: nowrap !important;
}

.st-key-story_prose p {
    font-family: 'Geist', sans-serif !important;
    font-size: 18px !important;
    line-height: 1.8 !important;
    color: var(--golpo-text) !important;
    margin: 0 0 12px 0 !important;
    word-break: break-word;
}

.st-key-story_prose strong {
    font-weight: 600 !important;
    color: var(--golpo-text) !important;
}

.st-key-story_meta p {
    font-family: 'Geist Mono', monospace !important;
    font-size: 12px !important;
    color: var(--golpo-muted) !important;
    margin: 0 !important;
}

.st-key-story_actions button {
    min-height: 36px !important;
    height: 36px !important;
    font-size: 13px !important;
    padding: 0 14px !important;
}

/* ---- Story Composer Surface (#121624, radius 24px, padding 12px) ---- */
.st-key-story_composer {
    background-color: var(--golpo-surface) !important;
    border-radius: 24px !important;
    padding: 12px 14px 10px 14px !important;
    border: none !important;
    gap: 8px !important;
}

.st-key-story_composer [data-testid="stChatInput"] {
    background: transparent !important;
    border: none !important;
    padding: 0 !important;
}

.st-key-story_composer [data-testid="stChatInput"] > div {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    padding: 0 !important;
    min-height: 44px !important;
    align-items: center !important;
}

.st-key-story_composer [data-testid="stChatInputTextArea"] {
    background: transparent !important;
    color: var(--golpo-text) !important;
    font-family: 'Geist', sans-serif !important;
    font-size: 15px !important;
    line-height: 1.5 !important;
    padding: 8px 48px 8px 6px !important;
    caret-color: var(--golpo-gold) !important;
}

.st-key-story_composer [data-testid="stChatInputTextArea"]::placeholder {
    color: var(--golpo-muted) !important;
    opacity: 1 !important;
}

.st-key-story_composer [data-testid="stChatInputSubmitButton"] {
    width: 40px !important;
    height: 40px !important;
    min-width: 40px !important;
    min-height: 40px !important;
    border-radius: 999px !important;
    background-color: var(--golpo-gold) !important;
    color: var(--golpo-on-gold) !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    padding: 0 !important;
    right: 2px !important;
    bottom: 2px !important;
}

.st-key-story_composer [data-testid="stChatInputSubmitButton"]:disabled {
    background-color: rgba(255, 182, 39, 0.35) !important;
    color: var(--golpo-on-gold) !important;
    opacity: 1 !important;
}

/* Custom story mode: hide redundant dimmed up-arrow when opening input is empty */
.st-key-composer_mode_custom_wrap .st-key-story_composer [data-testid="stChatInputSubmitButton"]:disabled {
    display: none !important;
}

.st-key-story_composer [data-testid="stChatInputSubmitButton"] svg {
    color: var(--golpo-on-gold) !important;
    fill: var(--golpo-on-gold) !important;
    width: 18px !important;
    height: 18px !important;
}

.st-key-story_composer [data-testid="stChatInputSubmitButton"]:hover:not(:disabled) {
    background-color: #FFC64D !important;
}

/* ---- Form Inputs (Exact 48px height, 12px radius, #121624 surface — React Aria + BaseWeb) ---- */
[data-testid="stTextInputRootElement"],
[data-testid="stNumberInputContainer"],
[data-testid="stTextInput"] [data-baseweb="input"],
[data-testid="stNumberInput"] [data-baseweb="input"],
[data-testid="stSelectbox"] .react-aria-ComboBox > [role="group"],
[data-testid="stSelectbox"] [data-baseweb="select"] > div {
    background-color: var(--golpo-surface) !important;
    border: 1px solid transparent !important;
    border-radius: 12px !important;
    min-height: 48px !important;
    height: 48px !important;
    color: var(--golpo-text) !important;
    box-shadow: none !important;
    align-items: center !important;
    box-sizing: border-box !important;
}

[data-testid="stTextInputRootElement"]:focus-within,
[data-testid="stNumberInputContainer"]:focus-within,
[data-testid="stTextInput"] [data-baseweb="input"]:focus-within,
[data-testid="stNumberInput"] [data-baseweb="input"]:focus-within,
[data-testid="stSelectbox"] .react-aria-ComboBox > [role="group"]:focus-within,
[data-testid="stSelectbox"] [data-baseweb="select"] > div:focus-within {
    border-color: rgba(255, 182, 39, 0.55) !important;
    box-shadow: none !important;
}

[data-testid="stTextInputRootElement"] input,
[data-testid="stNumberInputContainer"] input,
[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input {
    color: var(--golpo-text) !important;
    font-family: 'Geist', sans-serif !important;
    font-size: 14px !important;
    background-color: transparent !important;
    height: 46px !important;
    line-height: 46px !important;
    padding: 0 16px !important;
}

[data-testid="stTextInputRootElement"] input::placeholder,
[data-testid="stNumberInputContainer"] input::placeholder,
[data-testid="stTextInput"] input::placeholder,
[data-testid="stNumberInput"] input::placeholder {
    color: var(--golpo-muted) !important;
    opacity: 1 !important;
}

[data-testid="stNumberInputContainer"] button,
[data-testid="stNumberInput"] button {
    height: 46px !important;
    background-color: transparent !important;
    border: none !important;
    color: var(--golpo-muted) !important;
}

[data-testid="stTextInput"] label p,
[data-testid="stNumberInput"] label p,
[data-testid="stSelectbox"] label p {
    font-size: 14px !important;
    color: var(--golpo-muted) !important;
    font-weight: 400 !important;
}

/* Tokens page Tokenize primary button = exact 48px height matching text input */
.st-key-tokens_submit_btn button {
    min-height: 48px !important;
    height: 48px !important;
    padding: 0 22px !important;
    font-size: 14px !important;
}

/* Timeline story pill selectbox = exact 40px pill (React Aria ComboBox + BaseWeb fallback) */
.st-key-timeline_story_select [data-testid="stSelectbox"] .react-aria-ComboBox > [role="group"],
.st-key-timeline_story_dropdown [data-testid="stSelectbox"] .react-aria-ComboBox > [role="group"],
.st-key-timeline_story_select [data-testid="stSelectbox"] [data-baseweb="select"] > div,
.st-key-timeline_story_select [data-baseweb="select"] > div {
    height: 40px !important;
    min-height: 40px !important;
    border-radius: 999px !important;
    background: var(--golpo-surface) !important;
    border: none !important;
    padding-left: 14px !important;
    padding-right: 10px !important;
}

/* ---- Token Visualizer Counts & Table ---- */
.st-key-tokens_counts p {
    font-size: 14px !important;
    color: var(--golpo-muted) !important;
    margin: 0 !important;
    line-height: 1.4 !important;
}

.stApp [data-testid="stMain"] .st-key-tokens_space_toggle button {
    font-size: 13px !important;
    min-height: 32px !important;
    height: 32px !important;
    padding: 0 10px !important;
    color: var(--golpo-muted) !important;
    background: transparent !important;
}

.stApp [data-testid="stMain"] .st-key-tokens_space_toggle button:hover {
    color: var(--golpo-text) !important;
    background: var(--golpo-surface) !important;
}

.st-key-tokens_table [data-testid="stTable"],
.st-key-tokens_table [data-testid="stTable"] > div {
    border: none !important;
    background: transparent !important;
    box-shadow: none !important;
    max-width: 100% !important;
    overflow-x: auto !important;
}

.st-key-tokens_table table {
    width: 100% !important;
    border-collapse: collapse !important;
    background: transparent !important;
    border: none !important;
}

.st-key-tokens_table thead tr th {
    background: transparent !important;
    color: var(--golpo-muted) !important;
    font-family: 'Geist', sans-serif !important;
    font-size: 12px !important;
    font-weight: 500 !important;
    border: none !important;
    border-bottom: 1px solid var(--golpo-line) !important;
    padding: 10px 12px 10px 0 !important;
    text-align: left !important;
}

.st-key-tokens_table tbody tr td {
    background: transparent !important;
    color: var(--golpo-text) !important;
    font-family: 'Geist Mono', monospace !important;
    font-size: 13px !important;
    border: none !important;
    border-bottom: 1px solid var(--golpo-line) !important;
    padding: 10px 12px 10px 0 !important;
    text-align: left !important;
}

/* ---- Timeline Controls, Scrubber, Labels & ECharts Wrapper ---- */
.st-key-timeline_chart_wrap [data-testid="stElementToolbar"] {
    display: none !important;
}

.st-key-timeline_scrubber [data-testid="stSlider"] {
    padding-top: 2px !important;
    padding-bottom: 2px !important;
}

.st-key-timeline_scrubber [data-testid="stSliderThumbValue"],
.st-key-timeline_scrubber [data-testid="stSliderTickBarMin"],
.st-key-timeline_scrubber [data-testid="stSliderTickBarMax"],
.st-key-setting_slider_temp [data-testid="stSliderThumbValue"],
.st-key-setting_slider_temp [data-testid="stSliderTickBarMin"],
.st-key-setting_slider_temp [data-testid="stSliderTickBarMax"],
.st-key-setting_slider_tokens [data-testid="stSliderThumbValue"],
.st-key-setting_slider_tokens [data-testid="stSliderTickBarMin"],
.st-key-setting_slider_tokens [data-testid="stSliderTickBarMax"] {
    display: none !important;
}

[data-testid="stSlider"] [data-baseweb="slider"] > div > div {
    height: 4px !important;
    border-radius: 999px !important;
}

.st-key-timeline_step_label p,
.st-key-timeline_candidates_label p {
    font-size: 14px !important;
    color: var(--golpo-muted) !important;
    margin: 0 !important;
}

.st-key-timeline_candidates_label {
    margin-top: 14px !important;
}

.st-key-timeline_chosen_label p {
    font-family: 'Geist Mono', monospace !important;
    font-size: 14px !important;
    color: var(--golpo-text) !important;
    margin: 0 !important;
    text-align: right !important;
}

/* ---- Model Explorer Key Figures & Hairline Details ---- */
[class*="st-key-model_kpi_"] {
    gap: 4px !important;
}

[class*="st-key-model_kpi_val_"] p {
    font-family: 'Baloo Da 2', sans-serif !important;
    font-size: 44px !important;
    font-weight: 600 !important;
    line-height: 1.08 !important;
    color: var(--golpo-text) !important;
    margin: 0 !important;
}

[class*="st-key-model_kpi_lbl_"] p {
    font-family: 'Geist', sans-serif !important;
    font-size: 14px !important;
    color: var(--golpo-muted) !important;
    margin: 0 !important;
}

[class*="st-key-model_detail_row_"] {
    border-bottom: 1px solid var(--golpo-line) !important;
    padding: 12px 0 !important;
    margin: 0 !important;
}

[class*="st-key-model_detail_lbl_"] p {
    font-family: 'Geist', sans-serif !important;
    font-size: 14px !important;
    color: var(--golpo-muted) !important;
    margin: 0 !important;
}

[class*="st-key-model_detail_val_"] p {
    font-family: 'Geist Mono', monospace !important;
    font-size: 14px !important;
    color: var(--golpo-text) !important;
    margin: 0 !important;
    text-align: right !important;
}

/* ---- Settings Rows & Gold Checkboxes (Dark Navy #14213D Checkmark) ---- */
[class*="st-key-setting_hdr_lbl_"] p {
    font-size: 14px !important;
    color: var(--golpo-text) !important;
    margin: 0 !important;
}

[class*="st-key-setting_hdr_val_"] p {
    font-family: 'Geist Mono', monospace !important;
    font-size: 14px !important;
    color: var(--golpo-muted) !important;
    margin: 0 !important;
    text-align: right !important;
}

[class*="st-key-setting_check_row_"] {
    border-bottom: 1px solid var(--golpo-line) !important;
    padding: 14px 0 !important;
    margin: 0 !important;
    align-items: center !important;
}

[class*="st-key-setting_check_lbl_"] p {
    font-size: 14px !important;
    line-height: 1.4 !important;
    color: var(--golpo-text) !important;
    margin: 0 !important;
}

[class*="st-key-setting_check_row_"] [data-testid="stCheckbox"] {
    margin: 0 !important;
    padding: 0 !important;
    display: flex !important;
    align-items: center !important;
}

[class*="st-key-setting_check_row_"] [data-testid="stCheckbox"] label {
    display: inline-flex !important;
    align-items: center !important;
    min-height: 24px !important;
    padding: 0 !important;
    margin: 0 !important;
}

[data-testid="stCheckbox"] label > span,
[data-testid="stCheckbox"] label > div {
    margin-top: 0 !important;
    border-radius: 5px !important;
}

[data-testid="stCheckbox"] svg,
[data-testid="stCheckbox"] svg path,
[data-testid="stCheckbox"] svg polyline {
    stroke: var(--golpo-on-gold) !important;
    color: var(--golpo-on-gold) !important;
}

/* ---- Error Banner ---- */
.st-key-api_error_banner {
    background-color: rgba(255, 107, 107, 0.08) !important;
    border-left: 3px solid #FF6B6B !important;
    border-radius: 12px !important;
    padding: 12px 16px !important;
}

.st-key-api_error_text p {
    font-size: 14px !important;
    color: #FFC9C3 !important;
    margin: 0 !important;
}

/* ---- Responsive Breakpoints (Tablet <= 900px, Mobile <= 600px) ---- */
@media (max-width: 900px) {
    [data-testid="stMainBlockContainer"],
    .main .block-container {
        padding: 48px 20px 36px 20px !important;
    }

    .stApp:has([data-testid="stBottom"]) [data-testid="stMainBlockContainer"],
    .stApp:has([data-testid="stBottom"]) .main .block-container {
        padding-bottom: 40px !important;
    }

    [data-testid="stBottom"] > div,
    [data-testid="stBottomBlockContainer"] {
        padding: 8px 20px 16px 20px !important;
    }
}

@media (max-width: 600px) {
    [data-testid="stMainBlockContainer"],
    .main .block-container {
        padding: 48px 16px 28px 16px !important;
    }

    .stApp:has([data-testid="stBottom"]) [data-testid="stMainBlockContainer"],
    .stApp:has([data-testid="stBottom"]) .main .block-container {
        padding-bottom: 44px !important;
    }

    [data-testid="stBottom"] > div,
    [data-testid="stBottomBlockContainer"] {
        padding: 8px 16px 14px 16px !important;
    }

    .st-key-story_empty_heading p,
    .st-key-story_empty_heading h1 {
        font-size: 26px !important;
    }

    .st-key-page_title h1,
    .st-key-page_title p {
        font-size: 24px !important;
    }

    .st-key-story_prose p {
        font-size: 16px !important;
        line-height: 1.75 !important;
    }

    [class*="st-key-model_kpi_val_"] p {
        font-size: 34px !important;
    }

    .st-key-story_empty_hero {
        min-height: calc(100vh - 120px) !important;
    }

    /* Fix #13: Prevent vertical placeholder slicing on 390px mobile composer */
    .st-key-story_composer [data-testid="stChatInput"] > div {
        min-height: 50px !important;
        align-items: center !important;
    }

    .st-key-story_composer [data-testid="stChatInputTextArea"] {
        min-height: 48px !important;
        font-size: 14px !important;
        line-height: 1.45 !important;
        padding: 10px 48px 10px 6px !important;
    }

    /* Fix #6: Zero horizontal overflow on Tokens 4-column table at 390px */
    .st-key-tokens_table table {
        table-layout: fixed !important;
        width: 100% !important;
        max-width: 100% !important;
    }

    .st-key-tokens_table thead tr th,
    .st-key-tokens_table tbody tr td {
        font-size: 12px !important;
        padding: 8px 6px 8px 0 !important;
        overflow-wrap: anywhere !important;
        word-break: break-word !important;
    }

    .st-key-tokens_table thead tr th:nth-child(1),
    .st-key-tokens_table tbody tr td:nth-child(1) {
        width: 28% !important;
    }

    .st-key-tokens_table thead tr th:nth-child(2),
    .st-key-tokens_table tbody tr td:nth-child(2) {
        width: 16% !important;
    }

    .st-key-tokens_table thead tr th:nth-child(3),
    .st-key-tokens_table tbody tr td:nth-child(3) {
        width: 38% !important;
    }

    .st-key-tokens_table thead tr th:nth-child(4),
    .st-key-tokens_table tbody tr td:nth-child(4) {
        width: 18% !important;
    }

    /* Fix #16: Keep Step/Chosen line comfortable on 390px */
    .st-key-timeline_step_label p,
    .st-key-timeline_chosen_label p {
        font-size: 12.5px !important;
    }
}
</style>
"""


def inject_styles() -> None:
    """Inject GolpoGPT global theme CSS via st.html()."""
    st.html(_GLOBAL_CSS)
