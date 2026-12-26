# GolpoGPT Web — Architecture

> **Status:** Reflects completed **Phase 1 (Backend Foundation & Inference API)**, **Phase 2 (Database Architecture)**, **Phase 3 (Authentication & Conversation Management API)**, and the initial **Docker Compose** setup.

---

## 1. High-Level System Overview

GolpoGPT Web is a two-service full-stack application serving a custom **24.44M-parameter GPT story generation model** with user authentication, persistent conversation history, and step-by-step next-token probability inspection.

```mermaid
flowchart LR
    Browser["User Browser"]
    FE["Frontend Container\nStreamlit (:8501)"]
    BE["Backend Container\nFastAPI + Uvicorn (:8000)"]
    AUTH["Auth & Access Control\nArgon2id + JWT Bearer"]
    ML["Custom GPT Engine\nPyTorch + BPE Tokenizer"]
    W["Mounted Weights (:ro)\nBackend/weights/"]
    DB["SQLite Database\ngolpogpt.db (Docker Volume)"]

    Browser -->|"HTTP :8501"| FE
    Browser -->|"Swagger / API :8000"| BE
    FE -->|"REST JSON + Bearer JWT\n(http://backend:8000)"| BE
    BE --> AUTH
    BE --> ML
    ML --> W
    BE --> DB
```

---

## 2. Backend Layered Architecture (`Backend/app/`)

Every HTTP request flows through cleanly separated layers so ML code, HTTP routing, authentication, validation, and database queries stay decoupled:

```text
HTTP Request
   │
   ▼
main.py                        (FastAPI app, lifespan: init_db() + load_engine(), CORS, 4 routers)
   │
   ▼
api/dependencies.py            (HTTPBearer JWT verification, revocation check, get_current_user)
   │
   ▼
api/routes/                    (Thin HTTP handlers + clean status code mapping)
   ├── model_info.py           (GET /health, GET /model/info)
   ├── generation.py           (POST /generate)
   ├── authentication.py       (POST /auth/register, /login, /logout, GET /auth/me)
   └── conversations.py        (CRUD /conversations, /messages, /{id}/generate)
   │
   ▼
schemas/*_schema.py            (Pydantic v2 request & response contracts)
   ├── model_info_schema.py
   ├── inference_schema.py
   ├── generation_schema.py
   ├── authentication_schema.py
   └── conversation_schema.py
   │
   ├──► services/*_service.py  (ML lifecycle, locking, tensor serialization, timing stats)
   │       ├── generation_service.py
   │       ├── inference_service.py
   │       └── model_loader_service.py
   │              │
   │              ▼
   │       model/              (Pure PyTorch GPT & custom byte-level BPE tokenizer)
   │
   └──► database/              (SQLAlchemy 2.x + SQLite persistence)
           ├── database.py     (Engine, SessionLocal, Base, PRAGMA foreign_keys=ON, init_db, get_db)
           ├── models.py       (User, Conversation, Message ORM models)
           └── crud.py         (Owner-scoped CRUD functions)
```

### Core Infrastructure (`Backend/app/core/`)
- **`config.py`**: Loads environment variables from `.env` (project root or `Backend/`) and exposes a shared `settings` object with cross-platform paths (`BACKEND_DIR`, `WEIGHTS_DIR`, `DATABASE_URL`), generation defaults, CORS origins, and JWT config.
- **`logging_config.py`**: Configures structured stdout logging (`timestamp | LEVEL | logger | message`) via `logging.config.dictConfig`.
- **`security.py`**: Argon2id password hashing (`pwdlib.PasswordHash.recommended()`), HS256 JWT creation/verification (`PyJWT`), and a thread-safe in-memory `jti` revocation blocklist (auto-pruning expired tokens) for immediate `/auth/logout` invalidation.

---

## 3. Custom GPT Model Specifications

Loaded from `Backend/weights/model_config.json` and `Backend/weights/golpo_gpt_weights.pt` (~98 MB):

| Parameter | Value |
|---|---|
| Total parameters | `24,440,064` (~24.44M) |
| Vocabulary size | `8,192` (256 raw bytes + BPE merges + 3 special tokens) |
| Special tokens | `<\|user\|>`, `<\|assistant\|>`, `<\|endoftext\|>` (`id=8191`) |
| Embedding dimension | `384` |
| Attention heads | `6` (`64` dims/head, causal masked) |
| Transformer layers | `12` |
| Context window | `512` tokens (sinusoidal positional encoding) |
| Dropout | `0.1` |
| Best validation loss | `1.8493` (step `18,500` / `20,000`) |

### Key Inference Pipeline Design Decisions
- **Single-load lifecycle (`ModelLoader`):** Weights load once during FastAPI `lifespan` startup and unload on shutdown.
- **Thread-safe inference (`threading.Lock`):** Serializes concurrent PyTorch calls inside `InferenceService.generate()` to preserve deterministic `torch.manual_seed(seed)` behavior and avoid RAM/VRAM spikes.
- **Tensor-to-JSON boundary:** `Backend/model/inference.py` keeps returning PyTorch `Tensor` objects for notebooks and ML tests, while `InferenceService._serialize_token_log()` converts them into JSON-safe Python floats and lists (`context_text`, `selected_token_*`, `top_k_*`).

---

## 4. Database Architecture (`Backend/app/database/`)

Built with **SQLAlchemy 2.x** + **SQLite** (portable to PostgreSQL via `DATABASE_URL`):

```mermaid
erDiagram
    USERS ||--o{ CONVERSATIONS : owns
    CONVERSATIONS ||--o{ MESSAGES : contains

    USERS {
        int id PK
        string username UK
        string email UK
        string hashed_password
        bool is_active
        datetime created_at
    }

    CONVERSATIONS {
        int id PK
        int user_id FK
        string title
        datetime created_at
        datetime updated_at
    }

    MESSAGES {
        int id PK
        int conversation_id FK
        string role
        text content
        json generation_params
        json token_probabilities
        datetime created_at
    }
```

- **SQLite integrity:** Auto-creates the data directory (`Backend/data/` locally, `/app/data/` in Docker), enables `check_same_thread=False`, and executes `PRAGMA foreign_keys=ON` on every connection so `ON DELETE CASCADE` works cleanly.
- **Owner isolation:** Every conversation read, rename, delete, message-add, and in-conversation generation checks `Conversation.user_id == current_user.id`.

---

## 5. Authentication & Authorization Flow

1. **Register (`POST /auth/register`):** Validates input → checks username/email uniqueness (`409`) → hashes password with **Argon2id** → stores `User` (never returns `hashed_password`).
2. **Login (`POST /auth/login`):** Accepts username **or** email → verifies Argon2id hash (generic `401` on failure to prevent account enumeration) → signs JWT containing `sub` (`user_id`), `username`, `jti`, `iat`, `exp`.
3. **Protected Requests (`api/dependencies.py`):** `HTTPBearer` extracts the Bearer token → `get_token_payload` validates signature, expiry, and revocation status → `get_current_user` resolves the active `User` from SQLite.
4. **Logout (`POST /auth/logout`):** Records `(jti, exp)` in the thread-safe revocation table so subsequent calls with that token immediately receive `401 Unauthorized`.

---

## 6. Docker Architecture

Defined in `docker-compose.yml`, `Backend/Dockerfile`, and `Frontend/Dockerfile`:
- **`backend` (`golpogpt-backend`, port `8000`):** `python:3.11-slim` with **CPU-only PyTorch** in a dedicated cached layer, `./Backend/weights:/app/weights:ro` mount, and persistent `golpogpt_db:/app/data` SQLite volume.
- **`frontend` (`golpogpt-frontend`, port `8501`):** `python:3.11-slim` running headless Streamlit, communicating with `http://backend:8000` after `backend` passes its `/health` check (`service_healthy`).

---

## 7. Upcoming Layers (Phases 4–5)
- **Phase 4:** Full Streamlit multi-page UI (`Frontend/services/`, `Frontend/components/`, `Frontend/pages/`) including Login/Register, Chat, History, Settings, and interactive Token Probability Visualizer.
- **Phase 5:** Automated DB & Auth test suites (`test_database.py`, `test_authentication.py`) and final end-to-end Docker deployment verification.
