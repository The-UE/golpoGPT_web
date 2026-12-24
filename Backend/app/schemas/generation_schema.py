from typing import Optional
from pydantic import BaseModel, Field

from app.core.config import settings
from app.schemas.inference_schema import TokenProbabilityStep


class GenerationRequest(BaseModel):  # POST /generate (validation for GenerationService.generate_story(...))

    prompt: Optional[str] = Field(
        default=None,
        description="Optional raw prompt string (overrides topic/theme/style when provided)",
    )
    topic: Optional[str] = Field(default=None, description="Story topic, e.g. 'a lost puppy'")
    theme: Optional[str] = Field(default=None, description="Story theme, e.g. 'friendship'")
    style: Optional[str] = Field(default=None, description="Writing style, e.g. 'gentle'")
    story_start: str = Field(default="", description="Optional opening sentence to continue from")

    #Sampling controls 
    max_new_tokens: Optional[int] = Field(
        default=None,
        ge=1,
        le=settings.MAX_NEW_TOKENS_LIMIT,
        description=f"Max new tokens to generate (1 to {settings.MAX_NEW_TOKENS_LIMIT})",
    )
    temperature: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=2.0,
        description="Randomness (0.0 = greedy/deterministic, higher = more creative)",
    )
    top_k: Optional[int] = Field(
        default=None,
        ge=0,
        le=8192,
        description="Keep only top-k highest-probability tokens at each step (0 = full vocab)",
    )
    seed: Optional[int] = Field(
        default=None,
        description="Optional random seed for repeatable output",
    )
    stop_on_eos: bool = Field(
        default=True,
        description="Stop early if the model generates <|endoftext|>",
    )
    return_token_probs: bool = Field(
        default=False,
        description="If True, include step-by-step top-k token probabilities for visualization",
    )



class GenerationParameters(BaseModel):  # POST /generate (validation for GenerationService.generate_story()["parameters"])
    max_new_tokens: int
    temperature: float
    top_k: Optional[int]
    seed: Optional[int] = None
    stop_on_eos: bool
    return_token_probs: bool


class GenerationResponse(BaseModel):  # POST /generate (validation for GenerationService.generate_story() return dict)
    prompt: str = Field(..., description="Final prompt string fed into the model")
    generated_text: str = Field(..., description="Full generated story text")
    prompt_tokens: int = Field(..., description="Number of BPE tokens in the input prompt")
    generated_tokens: int = Field(..., description="Number of newly generated tokens")
    generation_time_ms: float = Field(..., description="Generation latency in milliseconds")
    tokens_per_second: float = Field(..., description="Generation speed (tokens/sec)")
    parameters: GenerationParameters = Field(..., description="Resolved generation settings used")
    token_probabilities: Optional[list[TokenProbabilityStep]] = Field(
        default=None,
        description="Per-step token probabilities (only returned when return_token_probs=True)",
    )

