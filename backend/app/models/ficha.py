"""
Modelo da tabela de Fichas de Produção
Representa cada ordem de produção de bolsas
"""
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class Ficha(Base):
    __tablename__ = "fichas"

    id = Column(Integer, primary_key=True, index=True)
    numero_ficha = Column(String(50), unique=True, nullable=False, index=True)
    modelo = Column(String(100), nullable=False)  # Modelo da bolsa
    quantidade = Column(Integer, nullable=False)  # Quantidade total de bolsas
    setor_atual = Column(String(50))  # Setor onde está atualmente
    status = Column(String(30), default="em_producao")  # em_producao, concluida, atrasada, parada
    data_inicio = Column(DateTime, default=datetime.utcnow)
    data_previsao_entrega = Column(DateTime)  # Previsão de conclusão
    prestador_id = Column(Integer, ForeignKey("prestadores.id"))  # Prestador responsável atual

    # Relacionamentos
    movimentacoes = relationship("Movimentacao", back_populates="ficha", cascade="all, delete-orphan")
    prestador = relationship("Prestador")

    def __repr__(self):
        return f"<Ficha(numero='{self.numero_ficha}', modelo='{self.modelo}', quantidade={self.quantidade})>"
