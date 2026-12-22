import time 
from typing import Any,Optional

from app.core.config import settings
from app.core.logging_config import get_logger
from model.inference import InferenceEngine

logger=get_logger(__name__)


class ModelLoader:
    
    def __init__(self)->None:
        self._engine: Optional[InferenceEngine]=None
        self._load_error:Optional[str] =None
        self._load_time_seconds:Optional[float] = None

    

    @property
    def is_loaded(self) -> bool: return self._engine is not None

    @property
    def load_error(self)->Optional[str]: return self._load_error

    @property
    def load_time_seconds(self)->Optional[float]: return self._load_time_seconds


    def load_engine(self)->Optional[InferenceEngine]:
        
        if self._engine is not None: return self._engine  #already loaded 
      
        
        logger.info("Loading GolpoGPT from %s ...",settings.WEIGHTS_DIR)

        start_time=time.perf_counter()

        try:
            self._engine=InferenceEngine(
                model_config_path=settings.model_config_path,
                model_weights_path=settings.model_weights_path,
                token_merges_path=settings.token_merges_path,
                model_vocab_path=settings.model_vocab_path,
                device=settings.MODEL_DEVICE,
            )
            self._load_error=None
            self._load_time_seconds=round(time.perf_counter()-start_time ,3)

            logger.info(
                "GolpoGPT loaded in %.3fs on device=%s (vocab=%d, ctx=%d)",
                self._load_time_seconds,
                self._engine.device,
                self._engine.vocab_size,
                self._engine.context_len,
            )

        except Exception as exc:
            self._engine=None
            self._load_error=str(exc)
            self._load_time_seconds=None
            
            logger.exception("Failed to load the GolpoGPT: %s",exc)
            
        return self._engine



    def unload_engine(self) -> None:
        self._engine = None
        logger.info("GolpoGPT model unloaded.")

    def get_engine(self) -> InferenceEngine:

        if self._engine is None:  raise RuntimeError(f"Model is not loaded: {self._load_error or 'not initialized'}")  
        return self._engine

    def get_model_info(self) -> dict[str, Any]:
        engine = self.get_engine()
        return {
            "device": str(engine.device),  
            "vocab_size": engine.vocab_size,
            "context_len": engine.context_len,
            "end_of_text_id": engine.end_of_text_id,
            "parameters": engine.model_info.get("parameters"),
            "best_val_loss": engine.model_info.get("best_val_loss"),
            "trained_steps": engine.model_info.get("trained_steps"),
            "load_time_seconds": self._load_time_seconds,
            "model_config": engine.model_config,
        }



model_loader = ModelLoader()

