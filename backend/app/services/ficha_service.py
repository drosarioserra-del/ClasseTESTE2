"""
Serviço de Fichas e Movimentações
Contém lógica de negócio para gestão de fichas de produção
"""
from sqlalchemy.orm import Session
from typing import List, Optional, Dict
from app.models.ficha import Ficha
from app.models.movimentacao import Movimentacao
from app.models.prestador import Prestador
from app.schemas.ficha import FichaCreate, FichaUpdate
from datetime import datetime, timedelta


class FichaService:
    """Serviço para operações com fichas de produção"""

    # Setores padrão do fluxo de produção
    SETORES = ["Corte", "Costura", "Acabamento", "Controle Qualidade", "Expedição"]

    def __init__(self, db: Session):
        self.db = db

    def criar_ficha(self, dados: FichaCreate) -> Ficha:
        """Cria uma nova ficha de produção"""
        # Verificar se número já existe
        existente = self.db.query(Ficha).filter(
            Ficha.numero_ficha == dados.numero_ficha
        ).first()

        if existente:
            raise ValueError(f"Ficha {dados.numero_ficha} já existe")

        # Criar ficha
        ficha = Ficha(**dados.model_dump())
        self.db.add(ficha)
        self.db.commit()
        self.db.refresh(ficha)

        # Registrar primeira movimentação (se setor informado)
        if dados.setor_atual:
            self.registrar_entrada_setor(ficha.id, dados.setor_atual)

        return ficha

    def listar_fichas(
        self,
        status: Optional[str] = None,
        setor: Optional[str] = None,
        modelo: Optional[str] = None
    ) -> List[Ficha]:
        """Lista fichas com filtros opcionais"""
        query = self.db.query(Ficha)

        if status:
            query = query.filter(Ficha.status == status)
        if setor:
            query = query.filter(Ficha.setor_atual == setor)
        if modelo:
            query = query.filter(Ficha.modelo == modelo)

        return query.all()

    def buscar_ficha(self, ficha_id: int) -> Optional[Ficha]:
        """Busca ficha por ID com movimentações"""
        return self.db.query(Ficha).filter(Ficha.id == ficha_id).first()

    def buscar_ficha_por_numero(self, numero: str) -> Optional[Ficha]:
        """Busca ficha por número"""
        return self.db.query(Ficha).filter(Ficha.numero_ficha == numero).first()

    def atualizar_ficha(
        self, ficha_id: int, dados: FichaUpdate
    ) -> Optional[Ficha]:
        """Atualiza dados da ficha"""
        ficha = self.buscar_ficha(ficha_id)
        if not ficha:
            return None

        dados_atualizados = dados.model_dump(exclude_unset=True)
        for campo, valor in dados_atualizados.items():
            setattr(ficha, campo, valor)

        self.db.commit()
        self.db.refresh(ficha)
        return ficha

    def registrar_entrada_setor(self, ficha_id: int, setor: str) -> Movimentacao:
        """Registra entrada de ficha em um setor"""
        # Se havia setor anterior, registrar saída
        ficha = self.buscar_ficha(ficha_id)
        if ficha and ficha.setor_atual:
            self.registrar_saida_setor(ficha_id, ficha.setor_atual)

        # Criar nova movimentação
        movimentacao = Movimentacao(
            ficha_id=ficha_id,
            setor=setor,
            data_entrada=datetime.utcnow()
        )
        self.db.add(movimentacao)

        # Atualizar setor atual da ficha
        ficha.setor_atual = setor
        ficha.status = "em_producao"

        self.db.commit()
        self.db.refresh(movimentacao)
        return movimentacao

    def registrar_saida_setor(self, ficha_id: int, setor: str) -> None:
        """Registra saída de ficha de um setor"""
        movimentacao = self.db.query(Movimentacao).filter(
            Movimentacao.ficha_id == ficha_id,
            Movimentacao.setor == setor,
            Movimentacao.data_saida == None
        ).first()

        if movimentacao:
            movimentacao.data_saida = datetime.utcnow()
            self.db.commit()

    def detectar_setor_atual(self, ficha_id: int) -> Optional[str]:
        """
        Detecta o setor atual baseado na última movimentação sem data de saída
        ETAPA 5 - Lógica de Produção item 1
        """
        movimentacao = self.db.query(Movimentacao).filter(
            Movimentacao.ficha_id == ficha_id,
            Movimentacao.data_saida == None
        ).first()

        return movimentacao.setor if movimentacao else None

    def calcular_tempo_medio_setor(self, setor: str, dias: int = 30) -> float:
        """
        Calcula tempo médio que as fichas ficam em um setor
        ETAPA 5 - Lógica de Produção item 2
        Retorna tempo em horas
        """
        data_limite = datetime.utcnow() - timedelta(days=dias)

        movimentacoes = self.db.query(Movimentacao).join(Ficha).filter(
            Movimentacao.setor == setor,
            Movimentacao.data_saida != None,
            Movimentacao.data_entrada >= data_limite
        ).all()

        if not movimentacoes:
            return 0.0

        tempos = []
        for mov in movimentacoes:
            diff = mov.data_saida - mov.data_entrada
            horas = diff.total_seconds() / 3600
            tempos.append(horas)

        return sum(tempos) / len(tempos)

    def calcular_tempo_restante_ficha(self, ficha: Ficha) -> Dict:
        """
        Calcula tempo restante para conclusão da ficha
        ETAPA 5 - Lógica de Produção item 3
        """
        setor_atual = ficha.setor_atual
        indice_atual = self.SETORES.index(setor_atual) if setor_atual in self.SETORES else 0

        setores_restantes = self.SETORES[indice_atual:]

        tempo_total_horas = 0
        detalhes = []

        for setor in setores_restantes:
            tempo_medio = self.calcular_tempo_medio_setor(setor)
            tempo_total_horas += tempo_medio
            detalhes.append({
                "setor": setor,
                "tempo_medio_horas": round(tempo_medio, 2)
            })

        return {
            "setores_restantes": setores_restantes,
            "tempo_total_horas": round(tempo_total_horas, 2),
            "tempo_total_dias": round(tempo_total_horas / 24, 2),
            "detalhes": detalhes
        }

    def prever_entrega(self, ficha: Ficha) -> Optional[datetime]:
        """
        Calcula previsão de entrega baseada no tempo restante
        ETAPA 5 - Lógica de Produção item 4
        """
        tempo_restante = self.calcular_tempo_restante_ficha(ficha)
        if not tempo_restante:
            return None

        horas_restantes = tempo_restante["tempo_total_horas"]
        previsao = datetime.utcnow() + timedelta(hours=horas_restantes)

        # Atualizar ficha com previsão
        ficha.data_previsao_entrega = previsao
        self.db.commit()

        return previsao

    def verificar_atraso(self, ficha: Ficha) -> bool:
        """Verifica se ficha está atrasada"""
        if not ficha.data_previsao_entrega:
            return False

        return datetime.utcnow() > ficha.data_previsao_entrega

    def finalizar_ficha(self, ficha_id: int) -> Optional[Ficha]:
        """Marca ficha como concluída"""
        ficha = self.buscar_ficha(ficha_id)
        if not ficha:
            return None

        # Registrar saída do último setor
        if ficha.setor_atual:
            self.registrar_saida_setor(ficha_id, ficha.setor_atual)

        ficha.status = "concluida"
        ficha.setor_atual = "Expedição"
        self.db.commit()
        self.db.refresh(ficha)
        return ficha

    def get_fichas_por_setor(self) -> Dict[str, int]:
        """Retorna quantidade de fichas em cada setor"""
        resultados = self.db.query(
            Ficha.setor_atual,
            self.db.query(Ficha).filter(Ficha.status == "em_producao").count()
        ).filter(
            Ficha.status == "em_producao"
        ).group_by(Ficha.setor_atual).all()

        return {r.setor_atual: r[1] for r in resultados if r.setor_atual}
