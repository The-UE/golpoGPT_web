import time
from typing import Any , Optional

from app.core.config import settings
from app.core.logging_config import get_logger
from app.services.inference_service import InferenceService,inference_service


logger=get_logger(__name__)


class GenerationService:

    def __init__(self,inference:InferenceService = inference_service)->None:
        self._inference=inference

    
    def generate_story(
        self,
        prompt: Optional[str] = None,          # Option A: user gives a complete raw prompt string
        topic: Optional[str] = None,           # Option B: user gives story topic/theme/style fields
        theme: Optional[str] = None,
        style: Optional[str] = None,
        story_start: str = "",                 # Optional opening sentence to continue from
        max_new_tokens: Optional[int] = None,  # None = fall back to settings.DEFAULT_MAX_NEW_TOKENS
        temperature: Optional[float] = None,   # None = fall back to settings.DEFAULT_TEMPERATURE
        top_k: Optional[int] = None,           # None = fall back to settings.DEFAULT_TOP_K
        seed: Optional[int] = None,            # Optional number to make random output repeatable
        stop_on_eos: bool = True,              # Stop early if the model outputs <|endoftext|>
        return_token_probs: bool = False,      # True = also return per-step top-k probabilities for charts
    ) -> dict[str, Any]:


     
        resolved_max_new_tokens = (
            settings.DEFAULT_MAX_NEW_TOKENS if max_new_tokens is None else max_new_tokens
        )
        resolved_max_new_tokens = min(resolved_max_new_tokens, settings.MAX_NEW_TOKENS_LIMIT)

        resolved_temperature = (
            settings.DEFAULT_TEMPERATURE if temperature is None else temperature
        )

        resolved_top_k = settings.DEFAULT_TOP_K if top_k is None else top_k

       
        if prompt is not None:
            final_prompt = prompt.strip()
            if not final_prompt:  raise ValueError("Prompt cannot be empty.")  #contains only blank spaces 

        else:                         
            final_prompt = self._inference.build_prompt( topic=topic, theme=theme, style=style, story_start=story_start,)

               
        prompt_tokens = self._inference.count_tokens(final_prompt)

        start_time = time.perf_counter()  # Start stopwatch

        generated_text, token_probs = self._inference.generate(
            prompt=final_prompt,
            max_new_tokens=resolved_max_new_tokens,
            temperature=resolved_temperature,
            top_k=resolved_top_k,
            seed=seed,
            stop_on_eos=stop_on_eos,
            return_token_probs=return_token_probs,
        )

        #Required time 
        elapsed_seconds = time.perf_counter() - start_time  # Stop stopwatch

        #Num of token generated
        if token_probs is not None:
             generated_tokens = len(token_probs)            
        else:
            total_tokens = self._inference.count_tokens(generated_text)
            generated_tokens = max(total_tokens - prompt_tokens, 0)

        # Convert sec to mil sec
        generation_time_ms = round(elapsed_seconds * 1000, 2)
        tokens_per_second = ( round(generated_tokens / elapsed_seconds, 2) if elapsed_seconds > 0 else 0.0 )
           
       

        
        logger.info( "Generated %d tokens in %.2f ms (%.2f tok/s | temp=%.2f | top_k=%s | probs=%s)",
                    generated_tokens, generation_time_ms, tokens_per_second, resolved_temperature, resolved_top_k, return_token_probs,)
           
        
        #Return everything in one clean dictionary for the API response
        return {
            "prompt": final_prompt,
            "generated_text": generated_text,
            "prompt_tokens": prompt_tokens,
            "generated_tokens": generated_tokens,
            "generation_time_ms": generation_time_ms,
            "tokens_per_second": tokens_per_second,
            "parameters": {
                "max_new_tokens": resolved_max_new_tokens,
                "temperature": resolved_temperature,
                "top_k": resolved_top_k,
                "seed": seed,
                "stop_on_eos": stop_on_eos,
                "return_token_probs": return_token_probs,
            },
            "token_probabilities": token_probs,
        }



generation_service = GenerationService()