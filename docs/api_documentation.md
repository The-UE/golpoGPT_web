# GolpoGPT API — Documentation

- **Local Base URL:** `http://localhost:8000`
- **Docker Internal URL (Frontend → Backend):** `http://backend:8000`
- **Interactive Swagger UI:** `http://localhost:8000/docs`
- **OpenAPI JSON:** `http://localhost:8000/openapi.json`

All endpoints are open and stateless — no authentication, cookies, or database are required. `CORS_ORIGINS` defaults to `*` and exposes the `X-Request-Id` response header so browser clients can cancel an active generation stream.

---

## Endpoint Summary

| Method | Path | Response Type | Description |
|---|---|---|---|
| `GET` | `/health` | `application/json` | Server health and model load status |
| `GET` | `/model/info` | `application/json` | Loaded model metadata and transformer hyperparameters |
| `POST` | `/generate` | `application/x-ndjson` | Live token-by-token streaming story generation |
| `POST` | `/generate/stop/{request_id}` | `application/json` | Immediately halt an active generation stream |
| `POST` | `/tokenize` | `application/json` | Encode English text with GolpoGPT's BPE tokenizer |

---

## 1. Model & Health Endpoints (`Backend/app/api/routes/model_info.py`)

### `GET /health`
Checks that the FastAPI server is running and reports whether the GolpoGPT model weights are loaded.

**Response (`200 OK` — `HealthResponse`):**
```json
{
  "status": "OK",
  "model_loaded": true,
  "device": "cuda",
  "model_error": null,
  "load_time_seconds": 3.89
}
```

| Field | Type | Description |
|---|---|---|
| `status` | `string` | Overall API health status (`"OK"`) |
| `model_loaded` | `boolean` | `true` when weights loaded successfully |
| `device` | `string \| null` | Active PyTorch device (`"cuda"` or `"cpu"`), or `null` if unloaded |
| `model_error` | `string \| null` | Error message if loading failed, otherwise `null` |
| `load_time_seconds` | `float \| null` | Model initialization duration in seconds |

---

### `GET /model/info`
Returns loaded model metadata, training statistics, and transformer architecture hyperparameters.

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
  "load_time_seconds": 3.89,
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

- **Errors:** `503 Service Unavailable` if model weights failed to load.

---

## 2. Story Generation Endpoints (`Backend/app/api/routes/generation.py`)

### `POST /generate` *(Streaming NDJSON)*
Streams generated English story tokens live as **newline-delimited JSON (`application/x-ndjson`)**, where each line is a complete JSON object. Generation stops immediately if the client disconnects or calls `POST /generate/stop/{request_id}`.

You can supply either:
- **Structured story fields** (`topic`, `theme`, `style`, optional `story_start`) — automatically formatted into `Topic: ... | Theme: ... | Style: ...\nStory: ...`, or
- **A raw `prompt`** — sent directly to the model (overrides `topic`, `theme`, `style`, and `story_start` when provided).

#### Request Body (`GenerationRequest`)
| Field | Type | Default | Constraints | Description |
|---|---|---|---|---|
| `prompt` | `string \| null` | `null` | Non-blank if set | Raw English prompt (overrides `topic`/`theme`/`style`) |
| `topic` | `string \| null` | `null` | — | Story topic (e.g. `"a lost puppy"`) |
| `theme` | `string \| null` | `null` | — | Story theme (e.g. `"friendship"`) |
| `style` | `string \| null` | `null` | — | Writing style (e.g. `"gentle"`) |
| `story_start` | `string` | `""` | — | Optional English opening sentence to continue from |
| `max_new_tokens` | `int \| null` | `250` | `1..512` | Maximum number of new tokens to generate |
| `temperature` | `float \| null` | `0.8` | `0.0..2.0` | Sampling randomness (`0.0` = greedy/deterministic) |
| `top_k` | `int \| null` | `50` | `0..8192` | Top-k cutoff (`0` = full vocabulary) |
| `seed` | `int \| null` | `null` | — | Optional integer seed for reproducible output |
| `stop_on_eos` | `bool` | `true` | — | Stop early when `<\|endoftext\|>` (`8191`) is generated |
| `return_token_probs` | `bool` | `false` | — | Include per-step top-k candidate token probabilities |

**Example Request (Structured Story Mode):**
```json
{
  "topic": "a lost puppy",
  "theme": "friendship",
  "style": "gentle",
  "story_start": "In a quiet village,",
  "max_new_tokens": 120,
  "temperature": 0.7,
  "top_k": 40,
  "seed": 42,
  "stop_on_eos": true,
  "return_token_probs": true
}
```

**Example Request (Raw Prompt Mode):**
```json
{
  "prompt": "Story: Once upon a time, a small robot woke up in an old workshop.",
  "max_new_tokens": 100,
  "temperature": 0.7,
  "top_k": 40
}
```

#### Response Headers (`200 OK`)
- `Content-Type: application/x-ndjson`
- `X-Request-Id: <hex-request-id>` (pass this ID to `POST /generate/stop/{request_id}` to halt mid-stream)

#### Streamed NDJSON Events
1. **`start` (`StreamStartEvent`) — emitted once before token generation:**
```json
{
  "type": "start",
  "request_id": "a1b2c3d4e5f6",
  "prompt": "Topic: a lost puppy | Theme: friendship | Style: gentle\nStory: In a quiet village,",
  "prompt_tokens": 21,
  "parameters": {
    "max_new_tokens": 120,
    "temperature": 0.7,
    "top_k": 40,
    "seed": 42,
    "stop_on_eos": true,
    "return_token_probs": true
  }
}
```

2. **`token` (`StreamTokenEvent`) — emitted once per generated token:**
```json
{
  "type": "token",
  "text": " a",
  "is_eos": false,
  "token_probability": {
    "step": 0,
    "context_text": "Topic: a lost puppy | Theme: friendship | Style: gentle\nStory: In a quiet village,",
    "selected_token_id": 258,
    "selected_token_text": " a",
    "selected_token_probability": 0.6141,
    "selected_token_rank": 0,
    "top_k_token_ids": [258, 412, 680],
    "top_k_token_texts": [" a", " there", " two"],
    "top_k_probabilities": [0.6141, 0.2302, 0.1048]
  }
}
```
*(When `return_token_probs` is `false`, `token_probability` is `null`.)*

3. **`done` (`StreamDoneEvent`) — final summary event:**
```json
{
  "type": "done",
  "request_id": "a1b2c3d4e5f6",
  "stopped": false,
  "prompt": "Topic: a lost puppy | Theme: friendship | Style: gentle\nStory: In a quiet village,",
  "generated_text": "Topic: a lost puppy | Theme: friendship | Style: gentle\nStory: In a quiet village, a girl named Alice found a lost puppy.",
  "prompt_tokens": 21,
  "generated_tokens": 11,
  "generation_time_ms": 215.4,
  "tokens_per_second": 51.07,
  "parameters": {
    "max_new_tokens": 120,
    "temperature": 0.7,
    "top_k": 40,
    "seed": 42,
    "stop_on_eos": true,
    "return_token_probs": true
  },
  "token_probabilities": [ "...list of TokenProbabilityStep objects, or null..." ]
}
```

- **Errors:**
  - `400 Bad Request` — blank `prompt` string.
  - `422 Unprocessable Entity` — parameter out of bounds or invalid type.
  - `503 Service Unavailable` — model weights are not loaded.

---

### `POST /generate/stop/{request_id}`
Immediately signals an active `/generate` stream to halt on the very next token step.

**Path Parameter:**
- `request_id` (`string`): The request ID returned in the `X-Request-Id` header or `start` event.

**Response (`200 OK` — `StopGenerationResponse`):**
```json
{
  "request_id": "a1b2c3d4e5f6",
  "stopped": true
}
```
*(Returns `"stopped": false` if the stream already finished or the ID does not exist.)*

---

## 3. Tokenizer Endpoint (`Backend/app/api/routes/tokenizer.py`)

### `POST /tokenize`
Encodes English text with GolpoGPT's 8,192-vocabulary byte-level BPE tokenizer and returns per-token IDs, decoded token text, raw hex bytes, byte lengths, and special-token flags.

#### Request Body (`TokenizeRequest`)
| Field | Type | Constraints | Description |
|---|---|---|---|
| `text` | `string` | `0..20000` chars | English text (and optional special tokens such as `<\|endoftext\|>`) to tokenize |

**Example Request:**
```json
{
  "text": "Once upon a time, a lost puppy.<|endoftext|>"
}
```

**Response (`200 OK` — `TokenizeResponse`):**
```json
{
  "text": "Once upon a time, a lost puppy.<|endoftext|>",
  "decoded_text": "Once upon a time, a lost puppy.<|endoftext|>",
  "token_count": 10,
  "char_count": 44,
  "byte_count": 44,
  "vocab_size": 8192,
  "tokens": [
    {
      "index": 0,
      "token_id": 3207,
      "text": "Once",
      "byte_hex": "4f6e6365",
      "byte_length": 4,
      "is_special": false
    },
    {
      "index": 1,
      "token_id": 1714,
      "text": " upon",
      "byte_hex": "2075706f6e",
      "byte_length": 5,
      "is_special": false
    },
    {
      "index": 2,
      "token_id": 258,
      "text": " a",
      "byte_hex": "2061",
      "byte_length": 2,
      "is_special": false
    },
    {
      "index": 3,
      "token_id": 634,
      "text": " time",
      "byte_hex": "2074696d65",
      "byte_length": 5,
      "is_special": false
    },
    {
      "index": 4,
      "token_id": 44,
      "text": ",",
      "byte_hex": "2c",
      "byte_length": 1,
      "is_special": false
    },
    {
      "index": 5,
      "token_id": 258,
      "text": " a",
      "byte_hex": "2061",
      "byte_length": 2,
      "is_special": false
    },
    {
      "index": 6,
      "token_id": 593,
      "text": " lost",
      "byte_hex": "206c6f7374",
      "byte_length": 5,
      "is_special": false
    },
    {
      "index": 7,
      "token_id": 2949,
      "text": " puppy",
      "byte_hex": "207075707079",
      "byte_length": 6,
      "is_special": false
    },
    {
      "index": 8,
      "token_id": 46,
      "text": ".",
      "byte_hex": "2e",
      "byte_length": 1,
      "is_special": false
    },
    {
      "index": 9,
      "token_id": 8191,
      "text": "<|endoftext|>",
      "byte_hex": "3c7c656e646f66746578747c3e",
      "byte_length": 13,
      "is_special": true
    }
  ]
}
```

- **Errors:**
  - `422 Unprocessable Entity` — `text` exceeds `20,000` characters or is missing.
  - `503 Service Unavailable` — model/tokenizer is not loaded.

---

## 4. Error Responses

FastAPI returns JSON errors with a `detail` field:

```json
{
  "detail": "Model is not loaded: not initialized"
}
```

| Status Code | Meaning |
|---|---|
| `400 Bad Request` | Invalid generation input (such as an empty/whitespace-only `prompt`) |
| `422 Unprocessable Entity` | Request payload failed Pydantic schema validation |
| `503 Service Unavailable` | Model weights or tokenizer failed to load on startup |
