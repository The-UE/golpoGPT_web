import torch
import torch.nn as nn
import math 

class EmbeddingLayer(nn.Module):
    def __init__(self,vocab_size=8192,embedding_dim=384):
        super().__init__()

        self.vocab_size=vocab_size
        self.embedding_dim=embedding_dim

        #initialization of embedding matrix 
        self.embedding=nn.Embedding(num_embeddings=self.vocab_size,embedding_dim=self.embedding_dim)

    def forward(self,token_ids):
        return self.embedding(token_ids)  # [tok_ids X embedding_dim]




class PositionalEmbedding(nn.Module):
    def __init__(self,embedding_dim:int=384,max_len=512): #max_len= context_size=512 token
        super().__init__()
        self.embedding_dim=embedding_dim
        self.max_len=max_len
        PEM=self._build_pos_embeded_matrix(max_len,embedding_dim) # builds the positional info embeded matrix 
        self.register_buffer("PEM",PEM,persistent=False)   # move it gpu


    @staticmethod
    def _build_pos_embeded_matrix(max_len:int=512,embedding_dim:int=384)->torch.Tensor:
        pem=torch.zeros(max_len,embedding_dim) #initialize with empty zeros

        pos=torch.arange(max_len,dtype=torch.float).unsqueeze(1) 

        freq = torch.exp(
            torch.arange(0, embedding_dim, 2, dtype=torch.float)
            * (-math.log(10000.0) / embedding_dim))

        pem[:, 0::2] = torch.sin(pos * freq)  # for even dimensions
        pem[:, 1::2] = torch.cos(pos * freq)  # for odd dimensions

        return pem


    def forward(self,E:torch.Tensor)->torch.Tensor:  # E-embedding,shape(B,T,embedding_dim)
        seq_len=E.size(1)
        return E+self.PEM[: seq_len]
