"""
Schemas Pydantic para Prestadores
Define estrutura de dados para requisições e respostas da API
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class PrestadorBase(BaseModel):
    """Schema base para Prestador"""
    nome: str = Field(..., min_length=1, max_length=200)
    codigo: str = Field(..., min_length=1, max_length=50)
    telefone: Optional[str] = None
    endereco: Optional[str] = None
    especialidade: Optional[str] = None
    status: str = "ativo"
    quantidade_mesas: int = 0
    capacidade_total: int = 0
    observacoes: Optional[str] = None


class PrestadorCreate(PrestadorBase):
    """Schema para criação de novo prestador"""
    pass


class PrestadorUpdate(BaseModel):
    """Schema para atualização parcial de prestador"""
    nome: Optional[str] = None
    telefone: Optional[str] = None
    endereco: Optional[str] = None
    especialidade: Optional[str] = None
    status: Optional[str] = None
    quantidade_mesas: Optional[int] = None
    capacidade_total: Optional[int] = None
    observacoes: Optional[str] = None


class PrestadorResponse(PrestadorBase):
    """Schema para resposta da API"""
    id: int

    class Config:
        from_attributes = True


class PrestadorComProdutividade(PrestadorResponse):
    """Schema com produtividade por modelo"""
    produtividade: list = []
    producao_recente: list = []
