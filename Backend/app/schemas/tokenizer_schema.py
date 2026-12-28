from pydantic import BaseModel, Field


class TokenizeRequest(BaseModel):
    text: str = Field(..., max_length=20000, description="Text to encode with GolpoGPT's BPE tokenizer")


class TokenItem(BaseModel):
    index: int = Field(..., description="0-based position in the token sequence")
    token_id: int = Field(..., description="Vocabulary ID of the token")
    text: str = Field(..., description="UTF-8 decoded display text for this token's raw bytes")
    byte_hex: str = Field(..., description="Hexadecimal representation of the token's raw bytes")
    byte_length: int = Field(..., description="Number of raw bytes in this token")
    is_special: bool = Field(..., description="True when the token is a reserved special token")


class TokenizeResponse(BaseModel):
    text: str
    decoded_text: str
    token_count: int
    char_count: int
    byte_count: int
    vocab_size: int
    tokens: list[TokenItem]
