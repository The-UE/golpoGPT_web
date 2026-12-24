from fastapi import APIRouter ,HTTPException
from app.schemas.model_info_schema import HealthResponse,ModelInfoResponse

from app.services.model_loader_service import model_loader


router=APIRouter(tags=["Model"])



@router.get("/health",response_model=HealthResponse)
def health_check()->HealthResponse: #GET/health
    device=str(model_loader.get_engine().device) if model_loader.is_loaded else None

    return HealthResponse(
        status="OK",
        model_loaded=model_loader.is_loaded,
        device=device,
        model_error=model_loader.load_error,
        load_time_seconds=model_loader.load_time_seconds,
    )


@router.get("/model/info",response_model=ModelInfoResponse)
def get_model_info()->ModelInfoResponse: #GET/model/info

    try:
        info=model_loader.get_model_info()
    
    except RuntimeError as exc:
        raise HTTPException(status_code=503,detail=str(exc)) from exc 
    
    return ModelInfoResponse(**info)
