"""
Rotas da API para Dashboard
Endpoints para métricas e visão geral do sistema
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from datetime import datetime, timedelta
from app.database import get_db
from app.models.ficha import Ficha
from app.models.movimentacao import Movimentacao
from app.models.prestador import Prestador
from app.models.producao_diaria import ProducaoDiaria

router = APIRouter()


@router.get("/resumo")
def dashboard_resumo(db: Session = Depends(get_db)):
    """
    Retorna resumo geral da produção para dashboard
    
    Inclui:
    - Total de fichas em produção
    - Fichas concluídas hoje
    - Fichas atrasadas
    - Produção total do dia
    - Prestadores ativos
    """
    agora = datetime.utcnow()
    hoje_inicio = agora.replace(hour=0, minute=0, second=0, microsecond=0)

    # Total de fichas em produção
    total_em_producao = db.query(Ficha).filter(
        Ficha.status == "em_producao"
    ).count()

    # Fichas concluídas hoje
    concluidas_hoje = db.query(Ficha).filter(
        Ficha.status == "concluida",
        Ficha.data_previsao_entrega >= hoje_inicio
    ).count()

    # Fichas atrasadas
    atrasadas = db.query(Ficha).filter(
        Ficha.status == "em_producao",
        Ficha.data_previsao_entrega < agora,
        Ficha.data_previsao_entrega != None
    ).count()

    # Produção total do dia
    producao_hoje = db.query(func.sum(ProducaoDiaria.quantidade)).filter(
        ProducaoDiaria.data == hoje_inicio.date()
    ).scalar() or 0

    # Prestadores ativos
    prestadores_ativos = db.query(Prestador).filter(
        Prestador.status == "ativo"
    ).count()

    return {
        "total_em_producao": total_em_producao,
        "concluidas_hoje": concluidas_hoje,
        "atrasadas": atrasadas,
        "producao_hoje": producao_hoje,
        "prestadores_ativos": prestadores_ativos,
        "data_atualizacao": agora
    }


@router.get("/producao/setores")
def producao_por_setor(db: Session = Depends(get_db)):
    """
    Retorna distribuição de fichas por setor
    
    Útil para identificar gargalos
    """
    resultados = db.query(
        Ficha.setor_atual,
        func.count(Ficha.id).label("quantidade")
    ).filter(
        Ficha.status == "em_producao"
    ).group_by(Ficha.setor_atual).all()

    return {
        r.setor_atual or "Não iniciado": r.quantidade
        for r in resultados
    }


@router.get("/producao/tendencia")
def tendencia_producao(dias: int = 7, db: Session = Depends(get_db)):
    """
    Retorna tendência de produção nos últimos dias
    
    Mostra evolução diária da produção
    """
    data_inicio = (datetime.utcnow() - timedelta(days=dias)).date()

    resultados = db.query(
        ProducaoDiaria.data,
        func.sum(ProducaoDiaria.quantidade).label("total")
    ).filter(
        ProducaoDiaria.data >= data_inicio
    ).group_by(ProducaoDiaria.data).order_by(ProducaoDiaria.data).all()

    return [
        {"data": str(r.data), "producao": r.total or 0}
        for r in resultados
    ]


@router.get("/gargalos")
def identificar_gargalos(db: Session = Depends(get_db)):
    """
    Identifica possíveis gargalos na produção
    
    Analisa:
    - Setores com mais fichas acumuladas
    - Tempo médio por setor
    - Setores com fichas paradas há mais tempo
    """
    # Quantidade de fichas por setor
    por_setor = db.query(
        Ficha.setor_atual,
        func.count(Ficha.id).label("quantidade")
    ).filter(
        Ficha.status == "em_producao"
    ).group_by(Ficha.setor_atual).all()

    # Calcular tempo médio por setor (últimos 30 dias)
    data_limite = datetime.utcnow() - timedelta(days=30)

    tempos_medios = db.query(
        Movimentacao.setor,
        func.avg(Movimentacao.data_saida - Movimentacao.data_entrada).label("tempo_medio")
    ).join(Ficha).filter(
        Movimentacao.data_saida != None,
        Movimentacao.data_entrada >= data_limite
    ).group_by(Movimentacao.setor).all()

    # Identificar setor com maior fila
    gargalo = max(por_setor, key=lambda x: x.quantidade) if por_setor else None

    return {
        "fichas_por_setor": {
            r.setor_atual or "Não iniciado": r.quantidade
            for r in por_setor
        },
        "tempo_medio_por_setor_horas": {
            r.setor: (r.tempo_medio.total_seconds() / 3600) if r.tempo_medio else 0
            for r in tempos_medios
        },
        "gargalo_atual": {
            "setor": gargalo.setor_atual if gargalo else None,
            "quantidade_fichas": gargalo.quantidade if gargalo else 0
        }
    }


@router.get("/metricas/prestadores")
def metricas_prestadores(db: Session = Depends(get_db)):
    """
    Retorna métricas de desempenho dos prestadores
    
    Inclui eficiência, produção e capacidade
    """
    # Produção por prestador (últimos 7 dias)
    data_inicio = (datetime.utcnow() - timedelta(days=7)).date()

    producao_prestador = db.query(
        ProducaoDiaria.prestador_id,
        func.sum(ProducaoDiaria.quantidade).label("total_produzido"),
        func.count(func.distinct(ProducaoDiaria.data)).label("dias_trabalhados")
    ).filter(
        ProducaoDiaria.data >= data_inicio
    ).group_by(ProducaoDiaria.prestador_id).all()

    # Capacidade dos prestadores
    capacidades = db.query(
        Prestador.id,
        Prestador.nome,
        Prestador.capacidade_total
    ).filter(
        Prestador.status == "ativo"
    ).all()

    resultado = []
    for cap in capacidades:
        prod = next((p for p in producao_prestador if p.prestador_id == cap.id), None)
        
        total_produzido = prod.total_produzido if prod else 0
        dias_trabalhados = prod.dias_trabalhados if prod else 0
        
        capacidade_semanal = cap.capacidade_total * 7
        eficiencia = (total_produzido / capacidade_semanal * 100) if capacidade_semanal > 0 else 0

        resultado.append({
            "prestador_id": cap.id,
            "nome": cap.nome,
            "capacidade_diaria": cap.capacidade_total,
            "producao_semanal": total_produzido,
            "dias_trabalhados": dias_trabalhados,
            "eficiencia_percentual": round(eficiencia, 2)
        })

    # Ordenar por eficiência
    resultado.sort(key=lambda x: x["eficiencia_percentual"], reverse=True)

    return resultado
