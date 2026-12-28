# GolpoGPT Playground — Requirements & Project Specification

## 1. Functional Requirements & Current Status

| Area | Requirement | Status |
|---|---|---|
| **Model & Tokenizer** | Custom 24.44M-parameter GPT + byte-level BPE tokenizer (English & Bengali Unicode) | Done |
| **Core Backend** | Centralized `.env`/env-var config (`config.py`) and structured stdout logging (`logging_config.py`) | Done |
| **Inference & Tokenizer API** | `GET /health`, `GET /model/info`, `POST /generate` (NDJSON streaming), `POST /generate/stop/{request_id}`, and `POST /tokenize` | Done |
| **Probability Visualization Data** | Support `return_token_probs=True` returning JSON-safe per-step top-k token candidates, probabilities, and selected token rank | Done |
| **Streamlit Frontend (4 Pages)** | Multi-page `st.navigation` playground (`Chat`, `Settings & Model Info`, `Top-K Chart`, `Tokenizer`) with session-only state | Done |
| **Docker Deployment** | Stateless `backend` (`:8000`) + `frontend` (`:8501`) containers in `docker-compose.yml` with read-only weights mount and healthchecks | Done |

---

## 2. Non-Functional Requirements

- **Zero-Auth Stateless Serving:** No user accounts, login flow, or database persistence.
- **Cross-Platform Path Portability:** Works identically on Windows local dev (`Backend/weights/`) and Linux Docker containers (`/app/weights/`) without code edits.
- **Hardware Flexibility:** Auto-selects CUDA GPU when available locally (`torch` CUDA in `.venv`), and uses lightweight CPU-only PyTorch inside Docker (`Backend/Dockerfile`).
- **Thread-Safe Inference:** Concurrent API generation calls are serialized with `threading.Lock()` to preserve deterministic seeding and prevent memory spikes.
- **Strict API Validation & XSS Safety:** All API payloads use Pydantic v2 schemas; all dynamic token strings rendered in `st.html()` are escaped with `html.escape()`.
- **Weight & Secret Hygiene:** `.env` and `*.pt` model weights are excluded from Git via `.gitignore` and excluded from Docker images via `.dockerignore`.

---

## 3. System & Software Prerequisites

### Local Development
- **Python:** `3.11` (project `.venv` uses `3.11.9`)
- **PyTorch:** CUDA build for local GPU acceleration (or CPU build)
- **Backend packages (`Backend/requirements.txt`):** `fastapi`, `uvicorn[standard]`, `pydantic`, `python-dotenv`, `numpy`
- **Frontend packages (`Frontend/requirements.txt`):** `streamlit>=1.68.0`, `requests>=2.32.0`, `python-dotenv>=1.0.0`
- **Model Weights (required in `Backend/weights/`):**
  - `golpo_gpt_weights.pt` (~98 MB)
  - `model_config.json`
  - `merged_rules.json`
  - `vocab.json`

### Docker Deployment
- **Docker Desktop** (Linux containers mode) with **Docker Compose v2+**
- Exposed ports: `8000` (FastAPI Backend), `8501` (Streamlit Frontend)
