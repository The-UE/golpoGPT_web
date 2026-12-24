import threading
from typing import Any,Optional

from app.core.logging_config import get_logger
from app.services.model_loader_service import ModelLoader,model_loader

logger=get_logger(__name__)

# converts pytorch tensors into pyton's normal floats
def _serialize_token_log(raw_token_log:list[dict[str,Any]]) ->list[dict[str,Any]]:

    serialized: list[dict[str,Any]]=[]

    for entry in raw_token_log:

        tnsr_selected_prob = entry["selected_token_probability"]
        tnsr_top_k_probs = entry["top_k_probabilities"]

        serialized.append(
            {
                "step": int(entry["step"]),
                "context_text": entry["context_text"],
                "selected_token_id": int(entry["selected_token_id"]),
                "selected_token_text": str(entry["selected_token_text"]),
                "selected_token_probability": float(
                    tnsr_selected_prob.item() if hasattr(tnsr_selected_prob, "item") else tnsr_selected_prob
                ),
                "selected_token_rank": int(entry["selected_token_rank"]),
                "top_k_token_ids": [int(tok_id) for tok_id in entry["top_k_token_ids"]],
                "top_k_token_texts": list(entry["top_k_token_texts"]),      # decoded tokens list
                "top_k_probabilities": [
                    float(p)
                    for p in (tnsr_top_k_probs.tolist() if hasattr(tnsr_top_k_probs, "tolist") else tnsr_top_k_probs)
                ],
            }
        )

    return serialized



class InferenceService:

    def __init__(self,loader:ModelLoader=model_loader)->None:
        self._loader=loader
        self._lock=threading.Lock()
        

    #builds exacts promt accepted by GolpoGPT
    def build_prompt( self,topic: Optional[str]=None, theme: Optional[str]=None,style: Optional[str]=None, story_start: str="",  )->str:
    
        engine=self._loader.get_engine()
        return engine.build_prompt(topic=topic,theme=theme,style=style,story_start=story_start)


    #Finds token lengths
    def count_tokens(self,text:str)->int:
        engine=self._loader.get_engine()
        return len(engine.tokenizer.encode(text)) 


    #generate 
    def generate(
        self, prompt:str, max_new_tokens:int, temperature:float,top_k:Optional[int],
        seed:Optional[int]=None,stop_on_eos:bool=True,return_token_probs:bool=False,
    )-> tuple[str,Optional[list[dict[str,Any]]]]:

        engine=self._loader.get_engine()

        with self._lock:
            result=engine.generate_text(prompt=prompt,max_new_tokens=max_new_tokens,temperature=temperature,
                                        top_k=top_k,seed=seed,stop_on_eos=stop_on_eos,return_token_probs=return_token_probs)
        

        if return_token_probs:
            generated_text,raw_token_log=result
            return generated_text,_serialize_token_log(raw_token_log=raw_token_log)
        
        
        else: return result,None


inference_service=InferenceService()  


    
