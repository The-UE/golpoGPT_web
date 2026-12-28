from fastapi import APIRouter, HTTPException, status

from app.schemas.tokenizer_schema import TokenizeRequest, TokenizeResponse
from app.services.inference_service import inference_service

router = APIRouter(tags=["Tokenizer"])


@router.post("/tokenize", response_model=TokenizeResponse)
def tokenize_text(request: TokenizeRequest) -> TokenizeResponse:
    try:
        result = inference_service.tokenize_text(request.text)
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    return TokenizeResponse(**result)

