"""
Golpo GPT Inference Engine:
-Loads the Trained GPT model
-Loads the BPE tokenizer 
-Generate Texts 
-Exposes Tokens Probablities 

"""

#---------------IMPORTS-------------------
import json
import sys
import time
from pathlib import Path
import torch

#-------------------CONFIGS-------------
MODULES_DIR = Path(__file__).resolve().parent
ROOT = MODULES_DIR.parent  # ROOT=/Backend
for path_entry in (str(MODULES_DIR), str(ROOT)):
    if path_entry not in sys.path:sys.path.insert(0, path_entry)
        

from gpt import GPT
from tokenizer import BPETokenizer

WEIGHTS_DIR = ROOT / "weights"
CONFIG_PATH = WEIGHTS_DIR / "model_config.json"
MODEL_PATH = WEIGHTS_DIR / "golpo_gpt_weights.pt"
MERGES_PATH = WEIGHTS_DIR / "merged_rules.json"
VOCAB_PATH = WEIGHTS_DIR / "vocab.json"


# Generation defaults
MAX_NEW_TOKENS = 250
TEMPERATURE = 0.8
TOP_K = 50
SEED = 42


class InferenceEngine:

    def __init__(self,config_path=CONFIG_PATH,model_path=MODEL_PATH,merges_path=MERGES_PATH,vocab_path=VOCAB_PATH,device=None):

        #store file paths 
        self.config_path=Path(config_path)
        self.model_path=Path(model_path)
        self.merges_path=Path(merges_path)
        self.vocab_path=Path(vocab_path)

        #Initialize device 
        self.device=self._initialize_device(device)

        #Validate Files
        self._validate_paths()
        
        #load resources 
        self._load_model_config()
        self._load_tokenizer()
        self._load_model()


    """ ------------------------------Initialization Helpers------------------------------ """
    @staticmethod
    def _initialize_device(device):
        if device is None: device="cuda" if torch.cuda.is_available() else "cpu"
        return torch.device(device)

    
    #Validate paths 
    def _validate_paths(self):
        required_paths=[self.config_path,self.model_path,self.merges_path,self.vocab_path]
        for path in required_paths:
            if not path.exists(): raise FileNotFoundError(f"{path} not found!")
    

    #Load model Configuration 
    def _load_model_config(self):
        with open(self.config_path,"r",encoding="utf-8") as file:
             self.model_info=json.load(file)

        self.model_config=dict(self.model_info["model_config"])
        self.end_of_text_id=self.model_info["end_of_text_id"]

    

    #load Tokenizer 
    def _load_tokenizer(self):
        self.tokenizer=BPETokenizer()
        self.vocab,self.merges=self.tokenizer.load_tokenizer(str(self.merges_path))

        assert(len(self.vocab)==self.model_config["vocab_size"]),"Vocab size does not match model_config.json"
        assert(self.tokenizer.EOT_id==self.end_of_text_id),"<|endoftext|> ID does not match model_config.json"

    
    #Load GPT model
    def _load_model(self):
        gpt_kwargs=dict(self.model_config)

        self.model=GPT(**gpt_kwargs).to(self.device)

        state_dict=torch.load(self.model_path,map_location=self.device,weights_only=True)
        self.model.load_state_dict(state_dict)
        self.model.eval()

        self.vocab_size=self.model.vocab_size
        self.context_len=self.model.context_len


    #Generation Utilities 
    def _set_seed(self,seed):
        if seed is None: return
        torch.manual_seed(seed)

        if self.device.type=="cuda": torch.cuda.manual_seed_all(seed)


    def _effective_top_k(self,top_k):

        if top_k is None or int(top_k)<=0: return None 
        return min(int(top_k),self.vocab_size)  # limits the topK<=Vocab size
    
    
    
    # Building Promt, encoding and decoding 
    @staticmethod
    def build_prompt(topic=None,theme=None,style=None,story_start="",):
        
        if topic is not None or theme is not None or style is not None:
            header=(
                f"Topic: {topic or ''} | "
                f"Theme: {theme or ''} | "
                f"Style: {style or ''}\n"
            )
        
        else: header=""
        if story_start: return f"{header}Story: {story_start.lstrip()}"
            
        return f"{header}Story:"

    


    def encode(self,text):
        
        token_ids=self.tokenizer.encode(text)
        if not token_ids: raise ValueError("Promt Produced zero tokens.")

        return torch.tensor([token_ids],dtype=torch.long,device=self.device) #returns tensor 
    


    def decode(self, token_ids, skip_eos=True):

        if isinstance(token_ids, torch.Tensor):

            if token_ids.ndim == 0: ids = [token_ids.item()]
            elif token_ids.ndim == 2: ids = token_ids.squeeze(0).tolist()
            else: ids = token_ids.tolist()
             
        else: ids = list(token_ids)
        # filter end of texts  
        if skip_eos and self.end_of_text_id is not None:
            filtered_ids = []
            for token_id in ids:
                if token_id != self.end_of_text_id: filtered_ids.append(token_id)
             
            ids = filtered_ids

        return self.tokenizer.decode(ids)


    @torch.inference_mode()
    def generate_text(self, prompt=None, topic=None, theme=None, style=None, story_start="",
                    max_new_tokens=MAX_NEW_TOKENS, temperature=TEMPERATURE, top_k=TOP_K,
                    seed=None, stop_on_eos=True, return_token_probs=False):
        """
        Generate text one token at a time (autoregressive).

        Returns:
            generated_text                  if return_token_probs is False
            (generated_text, token_log)     if return_token_probs is True

        token_log has one entry per generation step, holding the top-k candidate
        tokens and their probabilities (used to plot a histogram per step).
        """
        self.model.eval()
        self._set_seed(seed)

        # ----Prompt -> token ids ----
        if prompt is None:
            prompt = self.build_prompt(topic=topic, theme=theme, style=style, story_start=story_start)
        generated_ids = self.encode(prompt)  # shape (1, seq_len)

        # ----Sampling config ----
        temperature = float(temperature)
        top_k = self._effective_top_k(top_k)  # None means "use the full vocab"
        token_log = []

        # ----Autoregressive loop ----
        for step in range(max_new_tokens):

            # Model only sees the last `context_len` tokens
            context_ids = generated_ids[:, -self.context_len:]

            # Forward pass; keep only the logits for the next-token position
            logits, _ = self.model(context_ids)
            next_token_logits = logits[:, -1, :].float()  # (1, vocab_size)

            # Temperature scaling (skipped for greedy decoding, temperature = 0)
            if temperature > 0:  next_token_logits = next_token_logits / temperature
               

            # Crop to the top-k candidates, sorted from most to least likely
            vocab_size = next_token_logits.size(-1)
            k = vocab_size if top_k is None else min(top_k, vocab_size)
            top_k_logits, top_k_ids = torch.topk(next_token_logits, k, dim=-1)  # both (1, k)

            # Softmax over only the k kept logits -> probabilities sum to 1
            top_k_probs = torch.softmax(top_k_logits, dim=-1)  # (1, k)

            # Choose a position inside the k candidates
            if temperature <= 0: chosen_index = top_k_probs.argmax(dim=-1, keepdim=True)         # greedy: best candidate    
            else:  chosen_index = torch.multinomial(top_k_probs, num_samples=1)    # sample
               

            # Map the position back to the real vocab id
            next_token = top_k_ids.gather(-1, chosen_index)  # (1, 1)
            next_token_id = next_token.item()
            chosen_index_int = chosen_index.item()

            # Log this step (before the EOS check, so the stopping step is kept too)
            if return_token_probs:
                token_log.append({
                    "step": step,
                    "text_so_far": self.decode(generated_ids, skip_eos=False),   # text before this prediction
                    "chosen_token_id": next_token_id,
                    "chosen_token_text": self.decode([next_token_id], skip_eos=False),
                    "chosen_token_prob":top_k_probs[0][chosen_index_int],
                    "chosen_index": chosen_index_int,                            # which bar to highlight
                    "top_k_token_ids": top_k_ids[0].tolist(),
                    "top_k_token_texts": [self.decode([i], skip_eos=False) for i in candidate_ids],  # bar labels
                    "top_k_probs": top_k_probs[0].cpu(),                         # bar heights
                })

            # Stop at the end-of-text token
            if stop_on_eos and self.end_of_text_id is not None and next_token_id == self.end_of_text_id: break
               
            # Append the chosen token and continue
            generated_ids = torch.cat([generated_ids, next_token], dim=1)

        generated_text = self.decode(generated_ids)
        return (generated_text, token_log) if return_token_probs else generated_text
