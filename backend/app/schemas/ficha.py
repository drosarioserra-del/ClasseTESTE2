"""
Schemas Pydantic para Fichas de Produção
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class FichaBase(BaseModel):
    """Schema base para Ficha"""
    numero_ficha: str = Field(..., min_length=1, max_length=50)
    modelo: str = Field(..., min_length=1, max_length=100)
    quantidade: int = Field(..., gt=0)
    setor_atual: Optional[str] = None
    status: str = "em_producao"
    prestador_id: Optional[int] = None


class FichaCreate(FichaBase):
    """Schema para criação de ficha"""
    pass


class FichaUpdate(BaseModel):
    """Schema para atualização de ficha"""
    setor_atual: Optional[str] = None
    status: Optional[str] = None
    data_previsao_entrega: Optional[datetime] = None
    prestador_id: Optional[int] = None


class MovimentacaoResponse(BaseModel):
    """Schema para movimentação"""
    id: int
    ficha_id: int
    setor: str
    data_entrada: datetime
    data_saida: Optional[datetime] = None

    class Config:
        from_attributes = True


class FichaResponse(FichaBase):
    """Schema para resposta da API"""
    id: int
    data_inicio: datetime
    data_previsao_entrega: Optional[datetime] = None
    movimentacoes: List[MovimentacaoResponse] = []

    class Config:
        from_attributes = True


class FichaComDetalhes(FichaResponse):
    """Ficha com informações detalhadas"""
    tempo_no_setor_atual: Optional[float] = None  # em horas
    previsao_entrega: Optional[datetime] = None
    status_risco: Optional[str] = None  # normal, atencao, critico
