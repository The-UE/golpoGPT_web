import torch
import torch.nn as nn
import math


class MultiHeadAttention(nn.Module):
    def __init__(self,embedding_dim:int=384,num_heads:int=6,context_len:int=512,dropout:float=0.1): #context_len= context_size=512 token
        super().__init__()

        assert embedding_dim%num_heads==0, "embedding_dim must be divisible by num_heads"

        self.embedding_dim=embedding_dim
        self.num_heads=num_heads
        self.head_dim=embedding_dim//num_heads   # 384/6=64 dims per head
        self.context_len=context_len

        #projection matrices for query,key,value
        self.W_q=nn.Linear(embedding_dim,embedding_dim)
        self.W_k=nn.Linear(embedding_dim,embedding_dim)
        self.W_v=nn.Linear(embedding_dim,embedding_dim)

        self.W_o=nn.Linear(embedding_dim,embedding_dim)  # output projection (mixes all heads)

        self.attn_dropout=nn.Dropout(dropout)
        self.resid_dropout=nn.Dropout(dropout)

        #causal mask: lower triangular, 1= can look, 0= future token (blocked)
        mask=torch.tril(torch.ones(context_len,context_len))
        self.register_buffer("mask",mask,persistent=False)   # move it gpu


    def split_heads(self,X:torch.Tensor)->torch.Tensor:  # (B,T,embedding_dim) -> (B,num_heads,T,head_dim)
        B,T,_=X.shape
        X=X.view(B,T,self.num_heads,self.head_dim)
        return X.transpose(1,2)


    def merge_heads(self,X:torch.Tensor)->torch.Tensor:  # (B,num_heads,T,head_dim) -> (B,T,embedding_dim)
        B,_,T,_=X.shape
        X=X.transpose(1,2).contiguous()
        return X.view(B,T,self.embedding_dim)


    def forward(self,E:torch.Tensor)->torch.Tensor:  # E-embedding,shape(B,T,embedding_dim)
        T=E.size(1)

        Q=self.split_heads(self.W_q(E))   # (B,num_heads,T,head_dim)
        K=self.split_heads(self.W_k(E))
        V=self.split_heads(self.W_v(E))

        scores=(Q@K.transpose(-2,-1))/math.sqrt(self.head_dim)   # (B,num_heads,T,T) how much each token looks at other tokens
        scores=scores.masked_fill(self.mask[:T,:T]==0,float("-inf"))   # block the future tokens

        weights=torch.softmax(scores,dim=-1)
        weights=self.attn_dropout(weights)

        out=weights@V   # (B,num_heads,T,head_dim)
        out=self.merge_heads(out)   # (B,T,embedding_dim)

        return self.resid_dropout(self.W_o(out))
