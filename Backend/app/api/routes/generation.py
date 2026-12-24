from fastapi import APIRouter ,HTTPException
from app.schemas.generation_schema import GenerationRequest,GenerationResponse

from app.services.generation_service import generation_service


router=APIRouter(tags=["Generation"])

@router.post("/generate",response_model=GenerationResponse)
def generate_story(request:GenerationRequest)->GenerationResponse:
    
    try:

        result=generation_service.generate_story(
            prompt=request.prompt,
            topic=request.topic,
            theme=request.theme,
            style=request.style,
            story_start=request.story_start,
            max_new_tokens=request.max_new_tokens,
            temperature=request.temperature,
            top_k=request.top_k,
            seed=request.seed,
            stop_on_eos=request.stop_on_eos,
            return_token_probs=request.return_token_probs,
        )

    except RuntimeError as exc:
        raise HTTPException(status_code=503,detail=str(exc)) from exc
    
    except ValueError as exc:
        raise HTTPException(status_code=400,detail=str(exc)) from exc 
    

    return GenerationResponse(**result)