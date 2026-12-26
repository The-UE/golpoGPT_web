# GolpoGPT Web — API Documentation

- **Local Base URL:** `http://localhost:8000`
- **Docker Internal URL (Frontend → Backend):** `http://backend:8000`
- **Interactive Swagger UI:** `http://localhost:8000/docs` *(click **Authorize** to paste a JWT Bearer token)*
- **OpenAPI JSON:** `http://localhost:8000/openapi.json`

---

## 1. Model & Health Endpoints (`routes/model_info.py`)

### `GET /health`
Verifies that the FastAPI server is running and reports whether GolpoGPT weights loaded successfully.

**Response (`200 OK` — `HealthResponse`):**
```json
{
  "status": "OK",
  "model_loaded": true,
  "device": "cuda",
  "model_error": null,
  "load_time_seconds": 4.98
}
```

---

### `GET /model/info`
Returns loaded model metadata, training stats, and transformer architecture hyperparameters.

**Response (`200 OK` — `ModelInfoResponse`):**
```json
{
  "device": "cuda",
  "vocab_size": 8192,
  "context_len": 512,
  "end_of_text_id": 8191,
  "parameters": 24440064,
  "best_val_loss": 1.849306583404541,
  "trained_steps": 20000,
  "load_time_seconds": 4.98,
  "architecture": {
    "vocab_size": 8192,
    "embedding_dim": 384,
    "num_heads": 6,
    "num_layers": 12,
    "context_len": 512,
    "dropout": 0.1
  }
}
```
- **Errors:** `503 Service Unavailable` if weights failed to load.

---

## 2. Standalone Story Generation (`routes/generation.py`)

### `POST /generate`
Generates a story using GolpoGPT without persisting to a conversation. Accepts either a raw `prompt` **or** structured fields (`topic`, `theme`, `style`, `story_start`).

#### Request Body (`GenerationRequest`)
| Field | Type | Default | Constraints | Description |
|---|---|---|---|---|
| `prompt` | `string \| null` | `null` | Non-blank if set | Raw prompt (overrides `topic`/`theme`/`style`) |
| `topic` | `string \| null` | `null` | — | Story topic (e.g. `"a lost puppy"`) |
| `theme` | `string \| null` | `null` | — | Story theme (e.g. `"friendship"`) |
| `style` | `string \| null` | `null` | — | Writing style (e.g. `"gentle"`) |
| `story_start` | `string` | `""` | — | Optional opening sentence to continue from |
| `max_new_tokens` | `int \| null` | `250` | `1..512` | Max new tokens to generate |
| `temperature` | `float \| null` | `0.3` | `0.0..2.0` | Randomness (`0.0` = greedy/deterministic) |
| `top_k` | `int \| null` | `25` | `0..8192` | Top-k cutoff (`0` = full vocabulary) |
| `seed` | `int \| null` | `null` | — | Optional RNG seed for deterministic output |
| `stop_on_eos` | `bool` | `true` | — | Stop early on `<\|endoftext\|>` (`8191`) |
| `return_token_probs` | `bool` | `false` | — | Return step-by-step top-k token probabilities |

#### Example Response (`200 OK` — `GenerationResponse`)
```json
{
  "prompt": "Topic: a lost puppy | Theme: friendship | Style: gentle\nStory:",
  "generated_text": "Topic: a lost puppy | Theme: friendship | Style: gentle\nStory: In a quiet little town...",
  "prompt_tokens": 17,
  "generated_tokens": 15,
  "generation_time_ms": 270.89,
  "tokens_per_second": 55.37,
  "parameters": {
    "max_new_tokens": 15,
    "temperature": 0.7,
    "top_k": 5,
    "seed": 42,
    "stop_on_eos": true,
    "return_token_probs": true
  },
  "token_probabilities": [
    {
      "step": 0,
      "context_text": "Topic: a lost puppy | Theme: friendship | Style: gentle\nStory:",
      "selected_token_id": 547,
      "selected_token_text": " In",
      "selected_token_probability": 0.32884374,
      "selected_token_rank": 0,
      "top_k_token_ids": [547, 1204, 317, 2911, 4002],
      "top_k_token_texts": [" In", " Under", " A", " Suddenly", " Eagerly"],
      "top_k_probabilities": [0.32884374, 0.2412, 0.1895, 0.1401, 0.1003]
    }
  ]
}
```
- **Errors:** `400 Bad Request` (blank prompt), `422 Unprocessable Entity` (validation failure), `503 Service Unavailable` (model not loaded).

---

## 3. Authentication Endpoints (`routes/authentication.py`)

Protected routes require the header:
```http
Authorization: Bearer <access_token>
```

### `POST /auth/register`
Creates a new user account with an **Argon2id** hashed password.

**Request (`UserRegisterRequest`):**
```json
{
  "username": "alice",
  "email": "alice@example.com",
  "password": "securepassword123"
}
```
- Validation: `username` (`3–50` chars, `[a-zA-Z0-9_.-]`), `email` (valid email pattern), `password` (`8–128` chars).

**Response (`201 Created` — `UserResponse`):**
```json
{
  "id": 1,
  "username": "alice",
  "email": "alice@example.com",
  "is_active": true,
  "created_at": "2026-12-27T00:00:00Z"
}
```
- **Errors:** `409 Conflict` (duplicate username or email), `422 Unprocessable Entity`.

---

### `POST /auth/login`
Verifies credentials (accepts **either** `username` or `email`) and returns a signed JWT access token.

**Request (`UserLoginRequest`):**
```json
{
  "username_or_email": "alice",
  "password": "securepassword123"
}
```

**Response (`200 OK` — `TokenResponse`):**
```json
{
  "access_token": "<jwt-token>",
  "token_type": "bearer",
  "expires_in": 3600,
  "user": {
    "id": 1,
    "username": "alice",
    "email": "alice@example.com",
    "is_active": true,
    "created_at": "2026-12-27T00:00:00Z"
  }
}
```
- **Errors:** `401 Unauthorized` (invalid credentials), `403 Forbidden` (inactive account).

---

### `POST /auth/logout` *(Auth Required)*
Immediately revokes the caller's active JWT (`jti`) until its expiration timestamp.

**Response (`200 OK` — `AuthMessageResponse`):**
```json
{
  "message": "Logged out successfully."
}
```
- **Errors:** `401 Unauthorized` (missing, expired, invalid, or already-revoked token).

---

### `GET /auth/me` *(Auth Required)*
Returns the currently authenticated user's profile (`UserResponse`).

---

## 4. Conversation Management Endpoints (`routes/conversations.py`)

> **Access Control:** Every endpoint under `/conversations` requires a valid JWT Bearer token and strictly enforces `Conversation.user_id == current_user.id`. Accessing another user's conversation returns **`404 Not Found`**.

| Method & Path | Request Schema | Response Schema & Status | Description |
|---|---|---|---|
| `POST /conversations` | `ConversationCreateRequest` (`title`) | `ConversationSummary` (`201`) | Create a new conversation |
| `GET /conversations?limit=50&offset=0` | Query params (`limit: 1..200`, `offset >= 0`) | `list[ConversationSummary]` (`200`) | List user's conversations (most recently updated first) with `message_count` |
| `GET /conversations/{id}` | — | `ConversationDetailResponse` (`200`) | Retrieve conversation metadata + all messages in chronological order |
| `PATCH /conversations/{id}` | `ConversationUpdateRequest` (`title`) | `ConversationSummary` (`200`) | Rename an owned conversation |
| `DELETE /conversations/{id}` | — | Empty (`204 No Content`) | Delete conversation and cascade-delete all its messages |
| `POST /conversations/{id}/messages` | `MessageCreateRequest` | `MessageResponse` (`201`) | Save a `"user"` or `"assistant"` message (with optional `generation_params` & `token_probabilities`) |
| `POST /conversations/{id}/generate` | `GenerationRequest` | `GenerationResponse` (`200`) | Generate a story with GolpoGPT and automatically persist both the `"user"` prompt and `"assistant"` story (+ params & token probabilities) into the conversation |

- **Common Errors:** `401 Unauthorized` (missing/invalid/revoked JWT), `404 Not Found` (conversation missing or owned by another user), `400` / `422` / `503` on generation errors.
