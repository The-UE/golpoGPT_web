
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
MODEL_CONFIG_PATH = WEIGHTS_DIR / "model_config.json"
MODEL_WEIGHTS_PATH = WEIGHTS_DIR / "golpo_gpt_weights.pt"
TOKEN_MERGES_PATH = WEIGHTS_DIR / "merged_rules.json"
MODEL_VOCAB_PATH = WEIGHTS_DIR / "vocab.json"


# Generation defaults
MAX_NEW_TOKENS = 250
TEMPERATURE = 0.8
TOP_K = 50
SEED = 42


class InferenceEngine:

    def __init__(self,model_config_path=MODEL_CONFIG_PATH,model_weights_path=MODEL_WEIGHTS_PATH,token_merges_path=TOKEN_MERGES_PATH,model_vocab_path=MODEL_VOCAB_PATH,device=None):

        #store file paths 
        self.config_path=Path(model_config_path)
        self.model_path=Path(model_weights_path)
        self.merges_path=Path(token_merges_path)
        self.vocab_path=Path(model_vocab_path)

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
    def generate_text_stream(self, prompt=None, topic=None, theme=None, style=None, story_start="",
                             max_new_tokens=MAX_NEW_TOKENS, temperature=TEMPERATURE, top_k=TOP_K,
                             seed=None, stop_on_eos=True, return_token_probs=False, stop_event=None):
        """Yields one dict per generated token step and halts immediately when stop_event is set."""
        self.model.eval()
        self._set_seed(seed)

        if prompt is None:
            prompt = self.build_prompt(topic=topic, theme=theme, style=style, story_start=story_start)
        generated_ids = self.encode(prompt)

        temperature = float(temperature)
        top_k = self._effective_top_k(top_k)
        pending_bytes = bytearray()  # buffers incomplete multi-byte UTF-8 (e.g. Bengali) across tokens

        for step in range(max_new_tokens):
            if stop_event is not None and stop_event.is_set():
                break

            context_ids = generated_ids[:, -self.context_len:]
            logits, _ = self.model(context_ids)
            next_token_logits = logits[:, -1, :].float()

            if temperature > 0:
                next_token_logits = next_token_logits / temperature

            vocab_size = next_token_logits.size(-1)
            k = vocab_size if top_k is None else min(top_k, vocab_size)
            top_k_logits, top_k_ids = torch.topk(next_token_logits, k, dim=-1)
            top_k_probs = torch.softmax(top_k_logits, dim=-1)

            if temperature <= 0:
                chosen_top_k_index = top_k_probs.argmax(dim=-1, keepdim=True)
            else:
                chosen_top_k_index = torch.multinomial(top_k_probs, num_samples=1)

            next_token = top_k_ids.gather(-1, chosen_top_k_index)
            next_token_id = next_token.item()
            chosen_top_k_index_int = chosen_top_k_index.item()

            step_log = None
            if return_token_probs:
                top_k_list = top_k_ids[0].tolist()
                step_log = {
                    "step": step,
                    "context_text": self.decode(generated_ids, skip_eos=False),
                    "selected_token_id": next_token_id,
                    "selected_token_text": self.decode([next_token_id], skip_eos=False),
                    "selected_token_probability": top_k_probs[0][chosen_top_k_index_int],
                    "selected_token_rank": chosen_top_k_index_int,
                    "top_k_token_ids": top_k_list,
                    "top_k_token_texts": [self.decode([tid], skip_eos=False) for tid in top_k_list],
                    "top_k_probabilities": top_k_probs[0].cpu(),
                }

            is_eos = bool(stop_on_eos and self.end_of_text_id is not None and next_token_id == self.end_of_text_id)
            if is_eos:
                flushed = pending_bytes.decode("utf-8", errors="replace") if pending_bytes else ""
                pending_bytes.clear()
                yield {"token_text": flushed, "is_eos": True, "token_prob": step_log}
                break

            generated_ids = torch.cat([generated_ids, next_token], dim=1)
            pending_bytes.extend(self.tokenizer.vocab[next_token_id])
            try:
                delta_text = pending_bytes.decode("utf-8")
                pending_bytes.clear()
            except UnicodeDecodeError:
                delta_text = ""  # wait for next byte token to complete UTF-8 character

            yield {"token_text": delta_text, "is_eos": False, "token_prob": step_log}

        # Flush any leftover partial UTF-8 bytes if stopped or max_new_tokens reached
        if pending_bytes:
            yield {"token_text": pending_bytes.decode("utf-8", errors="replace"), "is_eos": False, "token_prob": None}
