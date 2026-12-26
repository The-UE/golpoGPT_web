# GolpoGPT Web — Requirements & Project Specification

## 1. Functional Requirements & Current Progress

| Area | Requirement | Status |
|---|---|---|
| **Model & Tokenizer** | Custom 24.44M-parameter GPT + byte-level BPE tokenizer (English & Bengali Unicode) | Done |
| **Core Backend** | Centralized `.env`/env-var config (`config.py`) and structured stdout logging (`logging_config.py`) | Done |
| **Inference API** | `GET /health`, `GET /model/info`, and `POST /generate` with configurable `max_new_tokens`, `temperature`, `top_k`, `seed`, `stop_on_eos` | Done |
| **Probability Visualization Data** | Support `return_token_probs=True` returning JSON-safe per-step top-k token candidates, probabilities, and selected token rank | Done |
| **Database Layer** | SQLAlchemy 2.x + SQLite with `User`, `Conversation`, and `Message` models, JSON columns, cascade deletes, and owner-scoped CRUD | Done |
| **Authentication** | Argon2id password hashing (`pwdlib`), JWT Bearer tokens (`PyJWT`), `jti` token revocation on logout, `/auth/register`, `/login`, `/logout`, `/me`, and `get_current_user` access control | Done |
| **Conversation API** | Create, list, view, rename, delete conversations, add messages, and generate-and-save stories strictly scoped to the authenticated owner | Done |
| **Streamlit Frontend** | Starter health & story-generation UI (`Frontend/app.py`) | Starter Done |
| **Full Frontend UI** | Login/Register pages, Chat UI, History page, Settings page, and interactive Token Probability Visualizer | Planned (Phase 4) |
| **Testing & Docker** | Tokenizer/Model/Service tests (`unittest`) + Dockerfiles & `docker-compose.yml` | In Progress (Phase 5) |

---

## 2. Non-Functional Requirements

- **Cross-Platform Path Portability:** Works identically on Windows local dev (`Backend/data/golpogpt.db`, `Backend/weights/`) and Linux Docker containers (`/app/data/golpogpt.db`, `/app/weights/`) without code edits.
- **Hardware Flexibility:** Auto-selects CUDA GPU when available locally (`torch` CUDA in `.venv`), and uses lightweight CPU-only PyTorch inside Docker (`Backend/Dockerfile`).
- **Thread-Safe Inference:** Concurrent API generation calls are serialized with `threading.Lock()` to preserve deterministic seeding and prevent memory spikes.
- **Security & Access Control:** Passwords are stored exclusively as Argon2id hashes; JWTs carry unique `jti` IDs for immediate logout revocation; cross-user conversation access is blocked at both route and CRUD layers (`404 Not Found`).
- **Data Integrity:** SQLite enforces `PRAGMA foreign_keys=ON` on every connection so deleting a user or conversation cleanly cascades to child rows.
- **Strict API Validation:** All incoming payloads and outgoing responses are validated via Pydantic v2 schemas (`*_schema.py`).
- **Secret Hygiene:** `.env`, `*.pt` model weights, and `*.db` files are excluded from Git via `.gitignore` and excluded from Docker images via `.dockerignore`.

---

## 3. System & Software Prerequisites

### Local Development
- **Python:** `3.11` (project `.venv` uses `3.11.9`)
- **PyTorch:** CUDA build for local GPU acceleration (or CPU build)
- **Backend packages (`Backend/requirements.txt`):** `fastapi`, `uvicorn[standard]`, `pydantic`, `SQLAlchemy`, `PyJWT`, `pwdlib[argon2]`, `python-dotenv`, `python-multipart`, `numpy`
- **Frontend packages (`Frontend/requirements.txt`):** `streamlit>=1.68.0`, `requests`, `plotly`, `pandas`, `python-dotenv`
- **Model Weights (required in `Backend/weights/`):**
  - `golpo_gpt_weights.pt` (~98 MB)
  - `model_config.json`
  - `merged_rules.json`
  - `vocab.json`

### Docker Deployment
- **Docker Desktop** (Linux containers mode) with **Docker Compose v2+**
- Exposed ports: `8000` (FastAPI Backend), `8501` (Streamlit Frontend)
