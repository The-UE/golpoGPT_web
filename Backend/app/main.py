import os 
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI,HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from model.inference import InferenceEngine





DEFAULT_DATABASE_URL = "sqlite:////app/data/golpogpt.db"
DATABASE_URL = os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)

# Default frontend addresses
DEFAULT_CORS_ORIGINS = ( "http://localhost:8501," "http://127.0.0.1:8501")
cors_origins = os.getenv("CORS_ORIGINS", DEFAULT_CORS_ORIGINS)
cors_origins = cors_origins.split(",")

CORS_ORIGINS = [] # Possible addr for frontends

for origin in cors_origins:
    origin = origin.strip()
    if origin:CORS_ORIGINS.append(origin)
        



def _ensure_sqlite_dir(daatabase_url: str) ->Optional[str]:
    if daatabase_url.startswith("sqlite:///"):
        db_path=Path(daatabase_url.removeprefix("sqlite:///"))
        db_path.parent.mkdir(parents=True,exist_ok=True)
        return str(db_path)
    
    return None


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.db_path=_ensure_sqlite_dir(DATABASE_URL)
    app.state.engine=None
    app.state.model_error=None

    try: 
        app.state.engine= InferenceEngine()
    except Exception as exc:
        app.state.model_error=str(exc)
    
    yield 
    app.state.engine=None


app=FastAPI(
    title="GolpoGPT API ",
    version="0.1.0",
    description="Stater Fastapi backend for GolpoGPT Docker setup",
    lifespan=lifespan,
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class GenerateRequest(BaseModel):
    topic: Optional[str] = Field(default="a lost puppy", description="Story topic")
    theme: Optional[str] = Field(default="friendship", description="Story theme")
    style: Optional[str] = Field(default="gentle", description="Writing style")
    story_start: str = Field(default="", description="Optional opening text")
    max_new_tokens: int = Field(default=120, ge=1, le=512)
    temperature: float = Field(default=0.8, ge=0.0, le=2.0)
    top_k: int = Field(default=50, ge=0, le=8192)
    seed: Optional[int] = Field(default=None)



@app.get("/health")
def health_check():
    engine: Optional[InferenceEngine] = app.state.engine
    return {
        "status": "ok",
        "model_loaded": engine is not None,
        "device": str(engine.device) if engine else None,
        "model_error": app.state.model_error,
        "sqlite_dir_ready": bool(app.state.db_path and Path(app.state.db_path).parent.exists()),
    }


@app.get("/model/info")
def model_info():
    engine: Optional[InferenceEngine] = app.state.engine
    if engine is None:
        raise HTTPException(
            status_code=503,
            detail=f"Model not loaded: {app.state.model_error or 'unknown error'}",
        )
    return {
        "device": str(engine.device),
        "vocab_size": engine.vocab_size,
        "context_len": engine.context_len,
        "end_of_text_id": engine.end_of_text_id,
        "parameters": engine.model_info.get("parameters"),
        "model_config": engine.model_config,
    }



@app.post("/generate")
def generate_story(request: GenerateRequest):
    engine: Optional[InferenceEngine] = app.state.engine
    if engine is None:
        raise HTTPException(
            status_code=503,
            detail=f"Model not loaded: {app.state.model_error or 'unknown error'}",
        )
    try:
        story = engine.generate_text(
            topic=request.topic,
            theme=request.theme,
            style=request.style,
            story_start=request.story_start,
            max_new_tokens=request.max_new_tokens,
            temperature=request.temperature,
            top_k=request.top_k,
            seed=request.seed,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {"story": story}