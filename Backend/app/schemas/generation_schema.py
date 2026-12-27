from typing import Literal, Optional

from pydantic import BaseModel, Field

from app.core.config import settings
from app.schemas.inference_schema import TokenProbabilityStep


class GenerationRequest(BaseModel):  # POST /generate (validation for GenerationService.stream_story(...))
    prompt: Optional[str] = Field(default=None, description="Optional raw prompt (overrides topic/theme/style when provided)")
    topic: Optional[str] = Field(default=None, description="Story topic, e.g. 'a lost puppy'")
    theme: Optional[str] = Field(default=None, description="Story theme, e.g. 'friendship'")
    style: Optional[str] = Field(default=None, description="Writing style, e.g. 'gentle'")
    story_start: str = Field(default="", description="Optional opening sentence to continue from")

    max_new_tokens: Optional[int] = Field(default=None, ge=1, le=settings.MAX_NEW_TOKENS_LIMIT, description=f"Max new tokens (1..{settings.MAX_NEW_TOKENS_LIMIT})")
    temperature: Optional[float] = Field(default=None, ge=0.0, le=2.0, description="Randomness (0.0 = greedy, higher = creative)")
    top_k: Optional[int] = Field(default=None, ge=0, le=8192, description="Keep top-k candidate tokens per step (0 = full vocab)")
    seed: Optional[int] = Field(default=None, description="Optional random seed for repeatable output")
    stop_on_eos: bool = Field(default=True, description="Stop early on <|endoftext|>")
    return_token_probs: bool = Field(default=False, description="Include per-step top-k token probabilities")

    model_config = {
        "json_schema_extra": {
            "example": {
                "topic": "a lost puppy",
                "theme": "friendship",
                "style": "gentle",
                "story_start": "",
                "max_new_tokens": 80,
                "temperature": 0.7,
                "top_k": 25,
                "seed": 42,
                "stop_on_eos": True,
                "return_token_probs": False,
            }
        }
    }


class GenerationParameters(BaseModel):  # resolved sampling settings used for a stream
    max_new_tokens: int
    temperature: float
    top_k: Optional[int]
    seed: Optional[int] = None
    stop_on_eos: bool
    return_token_probs: bool


class StreamStartEvent(BaseModel):  # NDJSON event 1: stream metadata & request_id
    type: Literal["start"] = "start"
    request_id: str
    prompt: str
    prompt_tokens: int
    parameters: GenerationParameters


class StreamTokenEvent(BaseModel):  # NDJSON event N: single streamed token (+ optional probability step)
    type: Literal["token"] = "token"
    text: str
    is_eos: bool = False
    token_probability: Optional[TokenProbabilityStep] = None


class StreamDoneEvent(BaseModel):  # NDJSON final event: complete/partial story & speed stats
    type: Literal["done"] = "done"
    request_id: str
    stopped: bool
    prompt: str
    generated_text: str
    prompt_tokens: int
    generated_tokens: int
    generation_time_ms: float
    tokens_per_second: float
    parameters: GenerationParameters
    token_probabilities: Optional[list[TokenProbabilityStep]] = None


class StopGenerationResponse(BaseModel):  # POST /generate/stop/{request_id} response
    request_id: str
    stopped: bool
