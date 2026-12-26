# GolpoGPT Web

A full-stack web application serving **GolpoGPT** — a custom **24.44M-parameter GPT** story generation model with a custom byte-level BPE tokenizer (supporting English and Bengali Unicode), JWT + Argon2 user authentication, persistent conversation history, and step-by-step next-token probability inspection.

Built with **FastAPI**, **PyTorch**, **SQLAlchemy (SQLite)**, **Streamlit**, and **Docker Compose**.

---

## Current Project Status

Tracking against [development_phase.md](development_phase.md):

- [x] **Model & Inference Engine:** Custom GPT architecture, BPE tokenizer, and trained 24.44M-param weights (`Backend/model/`, `Backend/weights/`)
- [x] **Initial Docker Setup:** Multi-container `Backend` + `Frontend` Dockerfiles, CPU PyTorch layer caching, read-only weights mount, persistent SQLite volume, and healthchecks
- [x] **Phase 1 — Backend Foundation & Inference API:** Config, structured logging, `ModelLoader`, `InferenceService`, `GenerationService`, Pydantic schemas, and `/health`, `/model/info`, `/generate` endpoints (with `return_token_probs=True`)
- [x] **Phase 2 — Database Architecture:** SQLAlchemy 2.x + SQLite engine (`PRAGMA foreign_keys=ON`), `User` / `Conversation` / `Message` models (with JSON columns for `token_probabilities`), and owner-scoped CRUD
- [x] **Phase 3 — Authentication & Conversation Management API:** Argon2id password hashing, JWT Bearer auth with `jti` logout revocation, `get_current_user` access control, `/auth/*`, and owner-scoped `/conversations/*` endpoints
- [ ] **Phase 4 — Full Streamlit Frontend:** Auth pages, chat UI, history, settings, and interactive token probability visualizer *(next up)*
- [ ] **Phase 5 — Final Tests & Deployment Polish:** DB/auth/API test suites and final end-to-end Docker verification

---

## Project Structure

```text
GolpoGPT_Web/
├── Backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── dependencies.py         # HTTPBearer JWT auth & get_current_user
│   │   │   └── routes/
│   │   │       ├── model_info.py       # GET /health, GET /model/info
│   │   │       ├── generation.py       # POST /generate
│   │   │       ├── authentication.py   # POST /auth/register, /login, /logout, GET /auth/me
│   │   │       └── conversations.py    # CRUD /conversations, /messages, /{id}/generate
│   │   ├── core/
│   │   │   ├── config.py               # Central Settings loaded from .env
│   │   │   ├── logging_config.py       # Structured stdout logging
│   │   │   └── security.py             # Argon2id hashing, JWT tokens & logout revocation
│   │   ├── database/
│   │   │   ├── database.py             # SQLAlchemy engine, SessionLocal, init_db, get_db
│   │   │   ├── models.py               # User, Conversation, Message ORM tables
│   │   │   └── crud.py                 # Owner-scoped CRUD operations
│   │   ├── schemas/                    # Pydantic v2 schemas (*_schema.py)
│   │   ├── services/                   # model_loader_service, inference_service, generation_service
│   │   └── main.py                     # FastAPI entrypoint (lifespan, CORS, all 4 routers)
│   ├── model/                          # Custom PyTorch GPT, BPE tokenizer & InferenceEngine
│   ├── weights/                        # Local model weights & tokenizer JSONs (mounted into Docker)
│   ├── tests/                          # Unit & integration tests (unittest)
│   ├── Dockerfile
│   └── requirements.txt
├── Frontend/
│   ├── app.py                          # Streamlit starter UI (connects to FastAPI backend)
│   ├── components/                     # Reusable Streamlit UI components (Phase 4)
│   ├── pages/                          # Multipage UI views (Phase 4)
│   ├── services/                       # Frontend API/auth clients (Phase 4)
│   ├── Dockerfile
│   └── requirements.txt
├── docs/
│   ├── architecture.md                 # System, ML, DB, Auth & Docker architecture
│   ├── api_documentation.md            # Full endpoint specs, JSON examples & error codes
│   └── requirements.md                 # Functional/non-functional requirements & stack
├── docker-compose.yml
├── development_phase.md
└── .env.example
```

---

## Quick Start

### Option 1: Run with Docker Compose (Recommended for Deployment)
1. Copy `.env.example` to `.env` and set a strong random `SECRET_KEY`.
2. Ensure **Docker Desktop** (Linux containers) is running and `Backend/weights/` contains the model files.
3. Build and start both containers from the project root:
   ```powershell
   docker compose up --build
   ```
4. Open in your browser:
   - **Frontend (Streamlit):** http://localhost:8501
   - **Backend Swagger UI:** http://localhost:8000/docs *(use the **Authorize** button with a JWT from `/auth/login`)*
   - **Backend Health:** http://localhost:8000/health

Stop containers (keeps SQLite data in the `golpogpt_db` volume):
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

Run all implemented backend tests (tokenizer, GPT architecture, services, and real CUDA model integration):
```powershell
.\.venv\Scripts\python.exe -m unittest discover -s Backend/tests -v
```

---

## Documentation
- [Architecture Overview](docs/architecture.md)
- [API Documentation](docs/api_documentation.md)
- [Requirements & Prerequisites](docs/requirements.md)
- [Development Roadmap](development_phase.md)
