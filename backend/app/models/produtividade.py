"""
Modelo da tabela de Produtividade por Modelo
Define quantas bolsas de cada modelo um prestador produz por dia
"""
from sqlalchemy import Column, Integer, String, Float, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base


class ProdutividadePorModelo(Base):
    __tablename__ = "produtividade_por_modelo"

    id = Column(Integer, primary_key=True, index=True)
    prestador_id = Column(Integer, ForeignKey("prestadores.id"), nullable=False)
    modelo = Column(String(100), nullable=False, index=True)  # Nome do modelo da bolsa
    bolsas_por_dia = Column(Integer, nullable=False, default=0)  # Capacidade diária para este modelo

    # Relacionamentos
    prestador = relationship("Prestador", back_populates="produtividade")

    def __repr__(self):
        return f"<Produtividade(prestador_id={self.prestador_id}, modelo='{self.modelo}', bolsas_dia={self.bolsas_por_dia})>"
