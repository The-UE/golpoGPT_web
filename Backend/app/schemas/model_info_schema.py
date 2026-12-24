from typing import Optional
from pydantic import BaseModel,Field


class HealthResponse(BaseModel):  #GET/health

    status: str =Field(...,description="overall API health status")
    model_loaded: bool =Field(...,description="True when model_loaded else False")

    device: Optional[str] =Field(default=None,description="Pytorch device (cuda/cpu)")
    model_error: Optional[str] =Field(default=None,description="Error details if model loading is failed else None")
    load_time_seconds: Optional[float] = Field(default=None, description="Seconds it took to load the model weights")



class ModelConfigSchema(BaseModel):  #validation of Weights/model_config.json["model_config"]

    vocab_size: int
    embedding_dim: int
    num_heads: int
    num_layers: int
    context_len: int
    dropout: float


class ModelInfoResponse(BaseModel):      #GET /model/info — matches model_loader.get_model_info()
     
    device: str = Field(..., description="Active PyTorch device ('cuda' or 'cpu')")
    vocab_size: int = Field(..., description="Total BPE vocabulary size (8192)")
    context_len: int = Field(..., description="Max context window length in tokens (512)")
    end_of_text_id: Optional[int] = Field(default=None, description="Token ID for <|endoftext|>")
    parameters: Optional[int] = Field(default=None, description="Total model parameter count")
    best_val_loss: Optional[float] = Field(default=None, description="Best validation loss during training")
    trained_steps: Optional[int] = Field(default=None, description="Number of training steps completed")
    load_time_seconds: Optional[float] = Field(default=None, description="Model load time in seconds")
    architecture: ModelConfigSchema = Field(..., description="Transformer architecture hyperparameters")