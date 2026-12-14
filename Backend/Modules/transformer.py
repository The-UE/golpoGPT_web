import torch
import torch.nn as nn
from Modules.multi_head_attention import MultiHeadAttention


class FeedForward(nn.Module):
    def __init__(self,embedding_dim:int=384,expansion:int=4,dropout:float=0.1):
        super().__init__()

        hidden_dim=embedding_dim*expansion   # 384*4=1536

        self.fc1=nn.Linear(embedding_dim,hidden_dim)   # expand
        self.act=nn.GELU()
        self.fc2=nn.Linear(hidden_dim,embedding_dim)   # shrink back
        self.dropout=nn.Dropout(dropout)

    def forward(self,X:torch.Tensor)->torch.Tensor:  # (B,T,embedding_dim)
        X=self.fc1(X)
        X=self.act(X)
        X=self.fc2(X)
        return self.dropout(X)




class TransformerBlock(nn.Module):
    def __init__(self,embedding_dim:int=384,num_heads:int=6,context_len:int=512,dropout:float=0.1):
        super().__init__()

        self.norm1=nn.LayerNorm(embedding_dim)
        self.attention=MultiHeadAttention(embedding_dim,num_heads,context_len,dropout)

        self.norm2=nn.LayerNorm(embedding_dim)
        self.feed_forward=FeedForward(embedding_dim,4,dropout)

    def forward(self,X:torch.Tensor)->torch.Tensor:  # (B,T,embedding_dim)
        X=X+self.attention(self.norm1(X))      # norm -> attention -> residual
        X=X+self.feed_forward(self.norm2(X))   # norm -> ffn -> residual
        return X
