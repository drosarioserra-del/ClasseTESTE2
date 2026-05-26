"""
Modelo da tabela de Prestadores (terceiros)
Representa os parceiros que produzem as bolsas
"""
from sqlalchemy import Column, Integer, String, Boolean, Float, Text
from sqlalchemy.orm import relationship
from app.database import Base


class Prestador(Base):
    __tablename__ = "prestadores"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(200), nullable=False, index=True)
    codigo = Column(String(50), unique=True, nullable=False, index=True)
    telefone = Column(String(50))
    endereco = Column(String(500))
    especialidade = Column(String(100))  # Ex: Corte, Costura, Acabamento
    status = Column(String(20), default="ativo")  # ativo, inativo, suspenso
    quantidade_mesas = Column(Integer, default=0)  # Número de mesas de produção
    capacidade_total = Column(Integer, default=0)  # Capacidade diária total em bolsas
    observacoes = Column(Text)

    # Relacionamentos
    produtividade = relationship("ProdutividadePorModelo", back_populates="prestador", cascade="all, delete-orphan")
    producao_diaria = relationship("ProducaoDiaria", back_populates="prestador", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Prestador(nome='{self.nome}', codigo='{self.codigo}')>"
