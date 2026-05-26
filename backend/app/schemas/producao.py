"""
Schemas Pydantic para Produção Diária
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import date, datetime


class ProducaoDiariaBase(BaseModel):
    """Schema base para Produção Diária"""
    prestador_id: int = Field(..., gt=0)
    modelo: str = Field(..., min_length=1, max_length=100)
    quantidade: int = Field(..., ge=0)
    data: date


class ProducaoDiariaCreate(ProducaoDiariaBase):
    """Schema para registro de produção"""
    pass


class ProducaoDiariaResponse(ProducaoDiariaBase):
    """Schema para resposta da API"""
    id: int

    class Config:
        from_attributes = True


class ProducaoConsolidada(BaseModel):
    """Produção consolidada por período"""
    prestador_id: int
    nome_prestador: str
    total_produzido: int
    dias_trabalhados: int
    media_diaria: float
    modelos_produzidos: list = []
