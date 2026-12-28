# GolpoGPT 24M — Interactive AI Story Playground

[![Try Live App](https://img.shields.io/badge/Try%20Live%20App-golpogptweb27.streamlit.app-FFB627?style=for-the-badge&logo=streamlit&logoColor=14213D)](https://golpogptweb27.streamlit.app/)
[![Live Backend](https://img.shields.io/badge/Backend%20API-Hugging%20Face%20Spaces-4ADE9A?style=for-the-badge&logo=huggingface&logoColor=14213D)](https://huggingface.co/spaces/Visitor26/GolpoGPT-backend)
[![PyTorch](https://img.shields.io/badge/AI%20Engine-Custom%2024.4M%20GPT-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white)](https://pytorch.org/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)

**Write short stories with a custom AI built from scratch — and look inside its brain as it chooses every single word.**

Unlike giant black-box chatbots, **GolpoGPT 24M** is a compact, transparent language model designed so anyone — students, writers, curious learners, or engineers — can watch an AI write word by word, stop it mid-sentence, inspect how it breaks sentences into pieces, and replay the **Top 10 word choices** it considered at every step.

> **No sign-up. No login. No data saved.** Just open the app and start creating. Your stories stay only in your current browser tab (`This session`) and disappear automatically when you refresh.

---

## Live Links

| Service | Link | What It Does |
|---|---|---|
| **Web App (Try It Live)** | https://golpogptweb27.streamlit.app/ | Open on desktop or mobile to write stories & explore the AI |
| **Live AI Backend (API)** | https://visitor26-golpogpt-backend.hf.space | Public FastAPI server running the 24.4M model |
| **Hugging Face Space** | https://huggingface.co/spaces/Visitor26/GolpoGPT-backend | Hosted model status page & backend logs |
| **API Health Check** | https://visitor26-golpogpt-backend.hf.space/health | Quick live status check (`OK`, device, load time) |

---

## What You Can Do With GolpoGPT

### 1. Start a Story Two Ways (`Story`)
Pick how you want to begin:
- **Free opening:** Type the first sentence of a story (for example, *"In a quiet village,"*) and let the AI continue it naturally.
- **Custom story:** Fill in a **Topic** (*"a lost puppy"*), **Theme** (*"friendship"*), and **Style** (*"gentle"*), plus an optional opening line, then click **Generate**.

![GolpoGPT New Story Screen](docs/screenshots/01_new_story.png)

---

### 2. Watch Stories Stream Live — and Stop Anytime
Words appear live on screen as the AI thinks. You can **halt generation instantly** mid-sentence, **Copy** the finished story, **Regenerate** a fresh version, or jump straight into the **Timeline** or **Tokens** view for that exact story. Recent stories stay clickable in the left sidebar under **This session**.

![GolpoGPT Active Story Reader](docs/screenshots/02_story_reader.png)

---

### 3. See How the AI Picks Every Word (`Prediction Timeline` — Top 10)
Every time an AI writes the next word, it secretly assigns a probability score to thousands of possible words. The **Prediction Timeline** lets you press **Play**, **Pause**, **Restart**, step **Previous / Next**, change playback speed (`0.5×`, `1×`, `2×`), or drag the timeline slider to inspect:
- Which exact piece the AI chose (highlighted in **gold**)
- How confident it was (percentage + rank, e.g., `76.59% · Rank #1`)
- The **Top 10 candidate words** the AI weighed at that exact moment

![GolpoGPT Prediction Timeline with Top-10 Probability Bars](docs/screenshots/04_prediction_timeline.png)

---

### 4. See How the AI Reads Text (`Token Visualizer`)
Language models don't read whole sentences the way humans do — they slice text into small word pieces called **tokens**. Paste any text (or switch to **Generated story** to inspect a story you just created) to view:
- Color-coded token chips with optional space markers (`·`)
- Total token, character, and byte counts
- A clean breakdown table showing each token's ID number, raw hex bytes, and whether it is a special control token like `<|endoftext|>`

![GolpoGPT Token Visualizer](docs/screenshots/03_token_visualizer.png)

---

### 5. Peek Under the Hood (`Model Explorer`)
Check live facts about the brain powering the app — including its **24.4M** learned weights, **12** neural layers, **6** attention heads, **512-token** memory window, vocabulary size (`8,192`), training progress (`20,000` steps), validation loss (`1.8493`), and active hardware (`CPU` or `CUDA` GPU).

![GolpoGPT Model Explorer](docs/screenshots/05_model_explorer.png)

---

### 6. Fine-Tune Creativity & Length (`Settings`)
Customize how the AI writes for your current session — no technical knowledge required:
- **Temperature (`0` to `2`):** Lower values (`0.3` default) keep stories steady and coherent; higher values make them wilder and more surprising.
- **Max new tokens (`1` to `512`):** Controls maximum story length (`412` default).
- **Top-K (`0` = all):** Limits how many top candidate words the AI can pick from (`50` default).
- **Seed (optional):** Enter any whole number to make the AI produce the **exact same story** every time you reuse that seed.
- **Toggles:** Choose whether to stop automatically at the end-of-story marker, record probabilities for the Timeline, or show `·` space markers.

![GolpoGPT Settings Screen](docs/screenshots/06_settings.png)

---


## For Developers

### Tech Stack
- **Model & Inference:** Custom 24.44M-parameter GPT + 8,192-vocab byte-level BPE tokenizer in PyTorch (`Backend/GPT/`)
- **Backend API:** FastAPI + Uvicorn with live `application/x-ndjson` streaming and instant cancellation (`X-Request-Id` + `threading.Event`)
- **Frontend UI:** Streamlit 1.68+, `httpx` streaming client, native ECharts SVG visualization for Top-10 probabilities, responsive desktop/tablet/mobile layout (`1440px` → `390px`)
- **Deployment:** Docker Compose locally; Hugging Face Spaces (Backend) + Streamlit Community Cloud (Frontend) in production

### REST & Streaming API
Full schemas and payload examples live in [`docs/api_documentation.md`](docs/api_documentation.md).

| Method | Endpoint | Response | Description |
|---|---|---|---|
| `GET` | `/health` | `application/json` | Server health, active device, and model load status |
| `GET` | `/model/info` | `application/json` | Model hyperparameters and training metrics |
| `POST` | `/generate` | `application/x-ndjson` | Live streaming `start` → `token` → `done` generation events |
| `POST` | `/generate/stop/{request_id}` | `application/json` | Immediately halt an active generation stream |
| `POST` | `/tokenize` | `application/json` | Encode text (up to 20,000 chars) into BPE tokens & hex bytes |

<details>
<summary><strong>Quick Start: Run Locally with Docker Compose or Python</strong></summary>

#### Prerequisites
Place the four trained model files in `Backend/weights/` (excluded from Git via `.gitignore`):
```text
Backend/weights/
├── golpo_gpt_weights.pt
├── model_config.json
├── merged_rules.json
└── vocab.json
```

#### Option 1 — Docker Compose (Recommended)
```bash
docker compose up -d --build
```
- Frontend: http://localhost:8501
- Backend Health: http://localhost:8000/health
- Swagger API Docs: http://localhost:8000/docs

Stop containers:
```bash
docker compose down
```

#### Option 2 — Local Python 3.11 (Supports CUDA GPU)
```bash
python -m venv .venv
# Windows: .\.venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install torch
pip install -r Backend/requirements.txt -r Frontend/requirements.txt
```

**Terminal 1 (Backend):**
```bash
uvicorn app.main:app --app-dir Backend --host 127.0.0.1 --port 8000 --reload
```

**Terminal 2 (Frontend):**
```bash
streamlit run Frontend/app.py --server.port 8501
```

</details>

<details>
<summary><strong>Repository Structure & Environment Variables</strong></summary>

```text
GolpoGPT_Web/
├── Backend/
│   ├── app/
│   │   ├── api/routes/             # model_info.py, generation.py, tokenizer.py
│   │   ├── core/                   # config.py, logging_config.py
│   │   ├── schemas/                # Pydantic v2 schemas
│   │   ├── services/               # model_loader_service, inference_service, generation_service
│   │   └── main.py                 # FastAPI entrypoint
│   ├── GPT/                        # Custom PyTorch GPT, attention, BPE tokenizer & InferenceEngine
│   ├── weights/                    # Local model weights (gitignored, mounted read-only in Docker)
│   ├── Dockerfile
│   └── requirements.txt
├── Frontend/
│   ├── .streamlit/config.toml      # Dark theme & typography config
│   ├── app_pages/                  # story.py, tokens.py, timeline.py, model.py, settings.py
│   ├── assets/                     # icon.svg, logo_dark.svg, logo_light.svg
│   ├── components/                 # styles.py, sidebar.py, composer.py, token_chips.py
│   ├── services/api.py             # Sole HTTP/NDJSON client module
│   ├── state/session.py            # Session-only state & defaults
│   ├── utils/formatting.py         # Text escaping, space markers & Top-10 helpers
│   ├── app.py                      # Streamlit st.navigation entrypoint
│   ├── Dockerfile
│   └── requirements.txt
├── .streamlit/config.toml          # Root Streamlit Community Cloud theme config
├── docs/
│   ├── api_documentation.md        # Complete REST & NDJSON API spec
│   ├── requirements.md             # Project requirements
│   └── screenshots/                # App screenshots embedded in README
├── docker-compose.yml
└── README.md
```

| Variable | Scope | Default | Description |
|---|---|---|---|
| `API_URL` | Frontend | `http://localhost:8000` | Backend URL (also reads `BACKEND_URL` and Streamlit `st.secrets`) |
| `PORT` / `FRONTEND_PORT` | Compose | `8000` / `8501` | Published host ports |
| `MODEL_DEVICE` | Backend | *(auto)* | `"cuda"`, `"cpu"`, or blank for auto-detection |
| `DEFAULT_TEMPERATURE` | Backend & Frontend | `0.3` | Default sampling temperature (`0.0`–`2.0`) |
| `DEFAULT_MAX_NEW_TOKENS` | Backend & Frontend | `412` | Default generation length (`1`–`512`) |
| `DEFAULT_TOP_K` | Backend & Frontend | `50` | Default Top-K cutoff (`0` = full vocabulary) |
| `CORS_ORIGINS` | Backend | `*` | Allowed CORS origins (`X-Request-Id` exposed automatically) |

</details>

---

## License

Released under the MIT License.
