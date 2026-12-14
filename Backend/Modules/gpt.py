
from typing import Optional
import torch
import torch.nn as nn
from Modules.embeddings import EmbeddingLayer,PositionalEmbedding
from Modules.transformer import TransformerBlock


class GPT(nn.Module):
    def __init__(self,vocab_size:int=8192,embedding_dim:int=384,num_heads:int=6,num_layers:int=6,context_len:int=512,dropout:float=0.1):
        super().__init__()

        self.vocab_size=vocab_size
        self.context_len=context_len   # context size

        self.token_embedding=EmbeddingLayer(vocab_size,embedding_dim)
        self.positional_embedding=PositionalEmbedding(embedding_dim,context_len)
        self.dropout=nn.Dropout(dropout)

        self.blocks=nn.ModuleList([TransformerBlock(embedding_dim,num_heads,context_len,dropout) for _ in range(num_layers)])

        self.final_norm=nn.LayerNorm(embedding_dim)
        self.lm_head=nn.Linear(embedding_dim,vocab_size,bias=False)   # language Model head -> score for every token in vocab

        self.apply(self._init_weights)
        self.lm_head.weight=self.token_embedding.embedding.weight   # weight tying (after init)


    @staticmethod
    def _init_weights(module):
        if isinstance(module,nn.Linear):
            nn.init.normal_(module.weight,mean=0.0,std=0.02)
            if module.bias is not None:nn.init.zeros_(module.bias)
            
        elif isinstance(module,nn.Embedding):
            nn.init.normal_(module.weight,mean=0.0,std=0.02)


    def forward(self,token_ids:torch.Tensor,targets:torch.Tensor=None):  # token_ids shape(B,T)
        E=self.token_embedding(token_ids)   # (B,T,embedding_dim)
        E=self.positional_embedding(E)      # add position info
        X=self.dropout(E)

        for block in self.blocks:X=block(X)

        X=self.final_norm(X)
        logits=self.lm_head(X)   # (B,T,vocab_size)

        loss=None
        if targets is not None:  loss=nn.functional.cross_entropy(logits.view(-1,self.vocab_size),targets.view(-1))
           
        return logits,loss


