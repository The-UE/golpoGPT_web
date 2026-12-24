from pydantic import BaseModel, Field


class TokenProbabilityStep(BaseModel):  # validation for each step in InferenceService._serialize_token_log()

    step: int = Field(..., description="0-based generation step number")
    context_text: str = Field(..., description="Text generated before picking this token")
    selected_token_id: int = Field(..., description="Vocabulary ID of the chosen token")
    selected_token_text: str = Field(..., description="Decoded string of the chosen token")
    selected_token_probability: float = Field(..., description="Softmax probability of the chosen token")
    selected_token_rank: int = Field(..., description="0-based rank of the chosen token inside the top_k lists")
    top_k_token_ids: list[int] = Field(..., description="Top-k candidate token IDs (sorted descending)")
    top_k_token_texts: list[str] = Field(..., description="Decoded strings for each top-k candidate")
    top_k_probabilities: list[float] = Field(..., description="Softmax probabilities for each top-k candidate")
