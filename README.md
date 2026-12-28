# GolpoGPT Playground

A lightweight, stateless web playground for serving **GolpoGPT** — a custom **24.44M-parameter GPT** story generation model with a custom 8,192-vocab byte-level BPE tokenizer, live token streaming, instant generation stop, next-token probability charts, and BPE tokenizer inspection.

No authentication, no user accounts, and no chat database — just open the app and interact with the model.

Built with **FastAPI**, **PyTorch**, **Streamlit**, and **Docker Compose**.

---

## Pages

1. **Chat (`pages/chat.py`):** Story Builder (`Topic`, `Theme`, `Style`, `Opening Line`) with quick presets, independent raw prompt chat, live streaming, unified **Stop** button, and **Continue** on any generated story.
2. **Settings (`pages/settings.py`):** Shared sampling controls (`temperature`, `top_k`, `max_new_tokens`, `seed`, `stop_on_eos`, `return_token_probs`) plus live **Model Info** from `GET /model/info`.
3. **Top-K Chart (`pages/predictions.py`):** Interactive `st.echarts_chart` horizontal bar chart and confidence-shaded token strip inspecting top-k candidate probabilities at every generation step.
4. **Tokenizer (`pages/tokenizer.py`):** Inspect how GolpoGPT's real `BPETokenizer` encodes either a generated story or your own custom text (English, Bengali, and special tokens) via `POST /tokenize`.

---

## Project Structure

```text
GolpoGPT_Web/
├── Backend/
│   ├── app/
│   │   ├── api/routes/
│   │   │   ├── model_info.py           # GET /health, GET /model/info
│   │   │   ├── generation.py           # POST /generate, POST /generate/stop/{request_id}
│   │   │   └── tokenizer.py            # POST /tokenize
│   │   ├── core/                       # config.py, logging_config.py
│   │   ├── schemas/                    # Pydantic v2 schemas
│   │   ├── services/                   # model_loader_service, inference_service, generation_service
│   │   └── main.py                     # FastAPI entrypoint
│   ├── GPT/                            # Custom PyTorch GPT, BPE tokenizer & InferenceEngine
│   ├── weights/                        # Local model weights & tokenizer JSONs (mounted read-only)
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
├── Frontend/
│   ├── .streamlit/config.toml          # Dark theme & headless server config
│   ├── pages/
│   │   ├── chat.py                     # Page 1: Story Chat
│   │   ├── settings.py                 # Page 2: Settings & Model Info
│   │   ├── predictions.py              # Page 3: Top-K Prediction Chart
│   │   └── tokenizer.py                # Page 4: BPE Tokenizer Inspector
│   ├── services/api.py                 # Thin HTTP client for FastAPI + NDJSON streaming
│   ├── utils/state.py                  # Shared st.session_state defaults & payload helpers
│   ├── tests/
│   ├── app.py                          # Streamlit st.navigation entrypoint
│   ├── Dockerfile
│   └── requirements.txt
├── docs/
│   ├── api_documentation.md
│   └── requirements.md
├── docker-compose.yml
├── development_phase.md
└── .env.example
```

---

## Quick Start

### Option 1: Run with Docker Compose (Recommended for Hosting)
1. Ensure `Backend/weights/` contains `golpo_gpt_weights.pt`, `model_config.json`, `merged_rules.json`, and `vocab.json`.
2. *(Optional)* Copy `.env.example` to `.env` to customize ports or default generation parameters.
3. Build and start both containers from the project root:
   ```powershell
   docker compose up --build
   ```
4. Open in your browser:
   - **Streamlit Playground:** http://localhost:8501
   - **Swagger API Docs:** http://localhost:8000/docs
   - **Backend Health:** http://localhost:8000/health

Stop containers:
```powershell
docker compose down
```

---

### Option 2: Run Locally with `.venv` (Recommended for Development & CUDA GPU)

**Terminal 1 — Backend (FastAPI + Uvicorn):**
```powershell
cd D:\GolpoGPT_Web\Backend
..\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

**Terminal 2 — Frontend (Streamlit):**
```powershell
cd D:\GolpoGPT_Web\Frontend
..\.venv\Scripts\streamlit.exe run app.py --server.port 8501
```

---

## Running Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s Backend/tests -v
.\.venv\Scripts\python.exe -m unittest discover -s Frontend/tests -v
```
