import re 
import json 


NUM_BYTE_TOKENS=256 
END_OF_TEXT_TOKEN = b"<|endoftext|>"
ASSISTANT=b"<|assistant|>"
USER= b"<|user|>"
SPECIAL_TOKENS=[USER,ASSISTANT,END_OF_TEXT_TOKEN]

WORD_CHARS = r"\w\u0980-\u09FF\u200c\u200d"
WORD_PATTERN = re.compile(rf" ?[{WORD_CHARS}]+| ?[^{WORD_CHARS}\s]+|\s+(?!\S)|\s+")

# regexes for the special tokens: SPLIT drops them (training), KEEP returns them too (encoding)
SPECIAL_ALT = "|".join(re.escape(t.decode("utf-8")) for t in SPECIAL_TOKENS)
SPECIAL_SPLIT = re.compile(SPECIAL_ALT)
SPECIAL_KEEP = re.compile(f"({SPECIAL_ALT})")


class Helpers:

    @staticmethod
    def read_text_in_chunks(file_path,chunk_chars): #PREPROCESSING  (file -> chunks -> words -> bytes)
        current_lines=[]
        current_size=0

        with open(file_path,"r",encoding="utf-8") as file:
            for line in file:
                current_lines.append(line)
                current_size+=len(line)

                if current_size>=chunk_chars:
                    yield "".join(current_lines)
                    current_lines=[]
                    current_size=0
        if current_lines: yield  "".join(current_lines)

 
    @staticmethod
    def sentence_to_words(sentence): return re.findall(WORD_PATTERN,sentence)

    @staticmethod
    def word_to_chars(word):return list(word.encode("utf-8"))

    @staticmethod
    def build_word_table(word_table,text_chunk): # args(dict,text) build unique words freq table
        for word in Helpers.sentence_to_words(text_chunk):
            word_tokens=tuple(Helpers.word_to_chars(word))

            if word_tokens in word_table:word_table[word_tokens]=word_table[word_tokens]+1 
            else:word_table[word_tokens]=1
        return len(word_table)

    @staticmethod
    def build_vocab():  # a new vocab with the 256 raw bytes: {0: b"\x00", ..., 255: b"\xff"}
        vocab={}
        for byte_val in range(NUM_BYTE_TOKENS):vocab[byte_val]=bytes([byte_val])
        return vocab

    @staticmethod
    def add_special_tokens(vocab): # adds the special tokens at the END of the vocab (<|endoftext|> is the last id)
        last_id=len(vocab)
        for token in SPECIAL_TOKENS:
            vocab[last_id]=token
            last_id+=1

        return last_id        


    @staticmethod
    def find_EOT_id(vocab): # finds the <|endoftext|> id (it is always the last id), None if the vocab doesn't have it
        last_id=len(vocab)-1

        if last_id in vocab and vocab[last_id]==END_OF_TEXT_TOKEN:return last_id
        return None
    

    @staticmethod
    def build_byte_pair_table(word_table): #build a table adjecent pairs,freq 
        byte_pair_table={}

        for word_tokens,freq in word_table.items():          
            for pos in range(len(word_tokens)-1):
                pair=(word_tokens[pos],word_tokens[pos+1])

                if pair in byte_pair_table: byte_pair_table[pair]=byte_pair_table[pair]+freq
                else: byte_pair_table[pair]=freq
        return byte_pair_table

    @staticmethod
    def find_HF_byte_pair(byte_pair_table): #most frequent byte pairs 
        best_pair, best_count = None, 0
        for p, c in byte_pair_table.items():
            if c > best_count or (c == best_count and best_pair is not None and p < best_pair): best_pair, best_count = p, c           
        return best_pair, best_count
    
    @staticmethod
    def add_new_merge_rule(vocab:dict,merges:dict,best_pair:tuple):
        new_id=len(vocab)
        vocab[new_id]=vocab[best_pair[0]]+vocab[best_pair[1]]
        merges[best_pair]=new_id
        return best_pair,new_id

    @staticmethod
    def merge_byte_pair_in_tokens(tokens,best_pair,new_id):
        merged_tokens=[]
        pos=0
        while pos<len(tokens):
            if pos<len(tokens)-1 and tokens[pos]==best_pair[0] and tokens[pos+1]==best_pair[1]:
                merged_tokens.append(new_id)
                pos+=2
            else:
                merged_tokens.append(tokens[pos])
                pos+=1
        return merged_tokens

    @staticmethod
    def update_word_table(word_table,new_id,best_pair):
        new_word_table={}
        for word_tokens,freq in word_table.items():
            new_word_tokens=tuple(Helpers.merge_byte_pair_in_tokens(word_tokens,best_pair,new_id))
            if new_word_tokens in new_word_table:new_word_table[new_word_tokens]=new_word_table[new_word_tokens]+freq
            else:new_word_table[new_word_tokens]=freq
        return new_word_table
    

    @staticmethod
    def find_earliest_merge_pair(byte_pairs,merge_table):
        merged_bp=None
        merged_id=None

        for bp in  byte_pairs:
            if bp in merge_table:
                if merged_id is None or merge_table[bp]<merged_id:
                    merged_bp=bp
                    merged_id=merge_table[bp]
        return merged_bp,merged_id

    @staticmethod
    def bytes_to_text(token_bytes):
        return token_bytes.decode("utf-8",errors="replace")  


class BPETokenizer:
    def __init__(self):
        self.reset()

    
    def reset(self):
        self.merges={}
        self.vocab={}
        self.word_cache={}
        self.EOT_id=None
        self.word_table={}
        self.special_to_id={}


    def setup_special_tokens(self): # adds the special tokens to the vocab and remembers their ids
        Helpers.add_special_tokens(self.vocab)
        self.EOT_id=Helpers.find_EOT_id(self.vocab)
        self.special_to_id={tok.decode("utf-8"):i for i,tok in self.vocab.items()
                            if i>=NUM_BYTE_TOKENS and tok in SPECIAL_TOKENS}

    
    def train_bpe(self,text,vocab_size,txt_chunk_size,verbose=False):
        self.reset()  #initialize all the dicts 
        chunk_no=0
        #step1: unique words, chunk by chunk 
        for text_chunk in Helpers.read_text_in_chunks(text,txt_chunk_size):
            chunk_no+=1
             
            #split at the special tokens so stories / user / assistant turns never merge across them
            for story_txt in SPECIAL_SPLIT.split(text_chunk):Helpers.build_word_table(self.word_table,story_txt)

            print(f"chunk:{chunk_no}        |       Unique Words:{len(self.word_table)}")

        #step2: building the initial vocab dict(256 bytes) 
        self.vocab=Helpers.build_vocab()
        

        #step: 3 to 5 in loop 
        while len(self.vocab)<vocab_size-len(SPECIAL_TOKENS):  #3 reserved tokens
            byte_pair_table=Helpers.build_byte_pair_table(self.word_table)   #step3:builds byte pairtable

            if len(byte_pair_table)==0:                                     
                print("Nothing left to Merge ,Stopping at Vocab Size",len(self.vocab))
                break

            best_pair,best_count=Helpers.find_HF_byte_pair(byte_pair_table)  #step4a:Finds high frequent pair
            best_pair,new_id=Helpers.add_new_merge_rule(self.vocab,self.merges,best_pair) #step4b:adding new merge rules  
            self.word_table=Helpers.update_word_table(self.word_table,new_id,best_pair)   #step5: updating the word table 


            if verbose:
                print(f"merge {new_id - 255:>3}: {self.vocab[best_pair[0]]!r} + {self.vocab[best_pair[1]]!r}"
                      f" -> {self.vocab[new_id]!r}  (id {new_id}, count {best_count})")

        self.setup_special_tokens()   

        return self.vocab,self.merges


    def encode_word(self,word): 
        word_tokens=tuple(Helpers.word_to_chars(word))
        if word_tokens in self.word_cache:return self.word_cache[word_tokens]

        tokens=list(word_tokens)
        while len(tokens)>1:
            byte_pairs=set(zip(tokens,tokens[1:]))
            best_pair,new_id=Helpers.find_earliest_merge_pair(byte_pairs,self.merges)
            if best_pair is None:break      # no more merge rules apply
            tokens=Helpers.merge_byte_pair_in_tokens(tokens,best_pair,new_id)

        self.word_cache[word_tokens]=tokens
        return tokens


    def encode(self,text):
        ids=[]
        for part in SPECIAL_KEEP.split(text):          # special tokens come out as their own parts
            if part in self.special_to_id:
                ids.append(self.special_to_id[part])
            else:
                for word in Helpers.sentence_to_words(part):
                    ids.extend(self.encode_word(word))
        return ids


    def decode(self,ids):
        token_bytes=b"".join(self.vocab[i] for i in ids)
        return Helpers.bytes_to_text(token_bytes)


    def save_tokenizer(self,vocab_path="vocab.json",merges_path="merges.json"):
        # vocab.json: human readable format
        readable={i:tok.decode("utf-8",errors="backslashreplace") for i,tok in self.vocab.items()}
        with open(vocab_path,"w",encoding="utf-8") as f:
            json.dump(readable,f,ensure_ascii=False,indent=1)

        # merges.json: merge rules in bytes pair
        merge_list=[[a,b] for (a,b),_ in sorted(self.merges.items(),key=lambda kv:kv[1])]
        with open(merges_path,"w",encoding="utf-8") as f:
            json.dump(merge_list,f)


    def load_tokenizer(self,merges_path="merges.json"):
        self.reset()
        with open(merges_path,"r",encoding="utf-8") as f:  merge_list=json.load(f)
       
        self.vocab=Helpers.build_vocab()
        for a,b in merge_list:  Helpers.add_new_merge_rule(self.vocab,self.merges,(a,b))   
        self.setup_special_tokens()

        return self.vocab,self.merges