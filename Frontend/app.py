import os 
import requests
import streamlit as st 

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000").rstrip("/")

st.set_page_config(page_title="GolpoGPT",layout="centered",)

st.title("GolpoGPT")
st.caption(f"Connected Backend:`{BACKEND_URL}`")


# --- 1. Backend health check ---
st.subheader("Backend status")

try:
    health_resp = requests.get(f"{BACKEND_URL}/health", timeout=5)
    health_resp.raise_for_status()
    health = health_resp.json()

    col1, col2, col3 = st.columns(3)
    col1.metric("API", health.get("status", "unknown").upper(), border=True, height="stretch")
    col2.metric(
        "Model",
        "Loaded" if health.get("model_loaded") else "Not loaded",
        border=True,
        height="stretch",
    )
    col3.metric("Device", health.get("device") or "N/A", border=True, height="stretch")

    if health.get("model_loaded"):
        st.success(
            "Backend container is reachable and GolpoGPT weights are loaded.",
            title="Ready",
            icon=":material/check_circle:",
        )
    else:
        st.warning(
            f"Backend is up, but model failed to load: {health.get('model_error')}",
            title="Weights not loaded",
            icon=":material/warning:",
        )
except requests.RequestException as exc:
    st.error(
        f"Could not reach `{BACKEND_URL}/health`: {exc}",
        title="Backend unreachable",
        icon=":material/error:",
    )

# --- 2. Quick story generation test ---
st.subheader("Test story generation")

with st.form("generate_story_form"):
    topic = st.text_input("Topic", value="a lost puppy")
    theme = st.text_input("Theme", value="friendship")
    style = st.text_input("Style", value="gentle")
    story_start = st.text_input("Story start (optional)", value="")

    col_tok, col_temp, col_topk = st.columns(3)
    max_new_tokens = col_tok.slider("Max new tokens", min_value=20, max_value=300, value=100, step=10)
    temperature = col_temp.slider("Temperature", min_value=0.0, max_value=1.5, value=0.8, step=0.1)
    top_k = col_topk.number_input("Top-K", min_value=0, max_value=500, value=50, step=5)

    submitted = st.form_submit_button(
        "Generate story",
        type="primary",
        icon=":material/auto_stories:",
        width="stretch",
    )

if submitted:
    payload = {
        "topic": topic,
        "theme": theme,
        "style": style,
        "story_start": story_start,
        "max_new_tokens": int(max_new_tokens),
        "temperature": float(temperature),
        "top_k": int(top_k),
    }
    with st.spinner("Generating story..."):
        try:
            resp = requests.post(f"{BACKEND_URL}/generate", json=payload, timeout=120)
            resp.raise_for_status()
            story = resp.json().get("story", "")
            with st.container(border=True):
                st.markdown(story)
        except requests.RequestException as exc:
            st.error(
                f"Generation request failed: {exc}",
                title="Request error",
                icon=":material/error:",
            )