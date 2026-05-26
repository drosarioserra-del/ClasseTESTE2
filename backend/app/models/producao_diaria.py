"""
Modelo da tabela de Produção Diária
Registra a produção realizada por cada prestador em cada dia
"""
from sqlalchemy import Column, Integer, String, Date, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base


class ProducaoDiaria(Base):
    __tablename__ = "producao_diaria"

    id = Column(Integer, primary_key=True, index=True)
    prestador_id = Column(Integer, ForeignKey("prestadores.id"), nullable=False)
    modelo = Column(String(100), nullable=False)  # Modelo produzido
    quantidade = Column(Integer, nullable=False, default=0)  # Quantidade produzida
    data = Column(Date, nullable=False)  # Data da produção

    # Relacionamentos
    prestador = relationship("Prestador", back_populates="producao_diaria")

    def __repr__(self):
        return f"<ProducaoDiaria(prestador_id={self.prestador_id}, data={self.data}, qtd={self.quantidade})>"
