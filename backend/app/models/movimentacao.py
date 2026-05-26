"""
Modelo da tabela de Movimentações
Registra a passagem da ficha por cada setor de produção
"""
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class Movimentacao(Base):
    __tablename__ = "movimentacoes"

    id = Column(Integer, primary_key=True, index=True)
    ficha_id = Column(Integer, ForeignKey("fichas.id"), nullable=False)
    setor = Column(String(50), nullable=False)  # Ex: Corte, Costura, Acabamento, Expedição
    data_entrada = Column(DateTime, default=datetime.utcnow)  # Quando entrou no setor
    data_saida = Column(DateTime)  # Quando saiu do setor (None = ainda está aqui)

    # Relacionamentos
    ficha = relationship("Ficha", back_populates="movimentacoes")

    def __repr__(self):
        return f"<Movimentacao(ficha_id={self.ficha_id}, setor='{self.setor}')>"
