"""
Serviço de Prestadores
Contém a lógica de negócio para gestão de prestadores
"""
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from app.models.prestador import Prestador
from app.models.produtividade import ProdutividadePorModelo
from app.models.producao_diaria import ProducaoDiaria
from app.schemas.prestador import PrestadorCreate, PrestadorUpdate
from datetime import datetime, timedelta


class PrestadorService:
    """Serviço para operações com prestadores"""

    def __init__(self, db: Session):
        self.db = db

    def criar_prestador(self, dados: PrestadorCreate) -> Prestador:
        """Cria um novo prestador"""
        # Verificar se código já existe
        existente = self.db.query(Prestador).filter(
            Prestador.codigo == dados.codigo
        ).first()

        if existente:
            raise ValueError(f"Prestador com código {dados.codigo} já existe")

        prestador = Prestador(**dados.model_dump())
        self.db.add(prestador)
        self.db.commit()
        self.db.refresh(prestador)
        return prestador

    def listar_prestadores(self, status: Optional[str] = None) -> List[Prestador]:
        """Lista todos os prestadores, opcionalmente filtrando por status"""
        query = self.db.query(Prestador)
        if status:
            query = query.filter(Prestador.status == status)
        return query.all()

    def buscar_prestador(self, prestador_id: int) -> Optional[Prestador]:
        """Busca um prestador por ID"""
        return self.db.query(Prestador).filter(Prestador.id == prestador_id).first()

    def atualizar_prestador(
        self, prestador_id: int, dados: PrestadorUpdate
    ) -> Optional[Prestador]:
        """Atualiza dados do prestador"""
        prestador = self.buscar_prestador(prestador_id)
        if not prestador:
            return None

        dados_atualizados = dados.model_dump(exclude_unset=True)
        for campo, valor in dados_atualizados.items():
            setattr(prestador, campo, valor)

        self.db.commit()
        self.db.refresh(prestador)
        return prestador

    def excluir_prestador(self, prestador_id: int) -> bool:
        """Exclui um prestador (soft delete - muda status)"""
        prestador = self.buscar_prestador(prestador_id)
        if not prestador:
            return False

        prestador.status = "inativo"
        self.db.commit()
        return True

    def cadastrar_produtividade(
        self, prestador_id: int, modelo: str, bolsas_por_dia: int
    ) -> ProdutividadePorModelo:
        """Cadastra produtividade de um prestador para um modelo específico"""
        # Verificar se já existe
        existente = self.db.query(ProdutividadePorModelo).filter(
            ProdutividadePorModelo.prestador_id == prestador_id,
            ProdutividadePorModelo.modelo == modelo
        ).first()

        if existente:
            existente.bolsas_por_dia = bolsas_por_dia
            self.db.commit()
            self.db.refresh(existente)
            return existente

        produtividade = ProdutividadePorModelo(
            prestador_id=prestador_id,
            modelo=modelo,
            bolsas_por_dia=bolsas_por_dia
        )
        self.db.add(produtividade)
        self.db.commit()
        self.db.refresh(produtividade)
        return produtividade

    def calcular_eficiencia(
        self, prestador_id: int, dias: int = 7
    ) -> dict:
        """
        Calcula eficiência do prestador nos últimos dias
        Compara produção real com capacidade teórica
        """
        prestador = self.buscar_prestador(prestador_id)
        if not prestador:
            return {"erro": "Prestador não encontrado"}

        data_inicio = datetime.utcnow().date() - timedelta(days=dias)

        # Buscar produção real
        producao_real = self.db.query(
            func.sum(ProducaoDiaria.quantidade).label("total")
        ).filter(
            ProducaoDiaria.prestador_id == prestador_id,
            ProducaoDiaria.data >= data_inicio
        ).scalar() or 0

        # Calcular capacidade teórica
        capacidades = self.db.query(ProdutividadePorModelo).filter(
            ProdutividadePorModelo.prestador_id == prestador_id
        ).all()

        capacidade_total = sum(p.bolsas_por_dia for p in capacidades)
        capacidade_periodo = capacidade_total * dias

        # Calcular eficiência
        eficiencia = 0
        if capacidade_periodo > 0:
            eficiencia = (producao_real / capacidade_periodo) * 100

        return {
            "prestador_id": prestador_id,
            "nome": prestador.nome,
            "producao_real": producao_real,
            "capacidade_teorica": capacidade_periodo,
            "eficiencia_percentual": round(eficiencia, 2),
            "periodo_dias": dias
        }

    def get_prestadores_com_fila(self) -> List[dict]:
        """
        Retorna prestadores com quantidade de fichas em produção
        Usado para balanceamento de carga
        """
        from app.models.ficha import Ficha

        resultados = self.db.query(
            Prestador.id,
            Prestador.nome,
            Prestador.capacidade_total,
            func.count(Ficha.id).label("fichas_em_producao")
        ).outerjoin(
            Ficha,
            (Ficha.prestador_id == Prestador.id) & (Ficha.status == "em_producao")
        ).filter(
            Prestador.status == "ativo"
        ).group_by(
            Prestador.id,
            Prestador.nome,
            Prestador.capacidade_total
        ).all()

        return [
            {
                "id": r.id,
                "nome": r.nome,
                "capacidade_total": r.capacidade_total,
                "fichas_em_producao": r.fichas_em_producao
            }
            for r in resultados
        ]
