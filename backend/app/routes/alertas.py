"""
Rotas da API para Sistema de Alertas
Endpoints para detecção e notificação de problemas na produção
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta
from typing import List, Dict
from app.database import get_db
from app.models.ficha import Ficha
from app.models.movimentacao import Movimentacao
from app.models.prestador import Prestador
from app.models.producao_diaria import ProducaoDiaria

router = APIRouter()


@router.get("/")
def listar_alertas(db: Session = Depends(get_db)):
    """
    **ETAPA 12 - SISTEMA DE ALERTAS**
    
    Retorna todos os alertas ativos do sistema
    
    Tipos de alertas:
    1. **risco_parada**: Material pode acabar antes da próxima entrega
    2. **atraso**: Ficha ultrapassou data de previsão de entrega
    3. **gargalo**: Setor com excesso de fichas acumuladas
    4. **fila_excedente**: Prestador com mais de 20 dias de fila (Regra dos 20 dias)
    """
    alertas = {
        "risco_parada": [],
        "atraso": [],
        "gargalo": [],
        "fila_excedente": []
    }

    agora = datetime.utcnow()

    # 1. Alertas de ATRASO
    # Fichas que ultrapassaram a previsão de entrega
    fichas_atrasadas = db.query(Ficha).filter(
        Ficha.status == "em_producao",
        Ficha.data_previsao_entrega < agora,
        Ficha.data_previsao_entrega != None
    ).all()

    for ficha in fichas_atrasadas:
        dias_atraso = (agora - ficha.data_previsao_entrega).days
        alertas["atraso"].append({
            "tipo": "atraso",
            "prioridade": "alta" if dias_atraso > 3 else "media",
            "ficha_id": ficha.id,
            "numero_ficha": ficha.numero_ficha,
            "modelo": ficha.modelo,
            "setor_atual": ficha.setor_atual,
            "dias_atraso": dias_atraso,
            "mensagem": f"Ficha {ficha.numero_ficha} atrasada há {dias_atraso} dias"
        })

    # 2. Alertas de GARGALO
    # Setores com mais de 10 fichas acumuladas
    contagem_setores = db.query(
        Ficha.setor_atual,
        func.count(Ficha.id).label("quantidade")
    ).filter(
        Ficha.status == "em_producao"
    ).group_by(Ficha.setor_atual).having(
        func.count(Ficha.id) > 10
    ).all()

    for setor_info in contagem_setores:
        alertas["gargalo"].append({
            "tipo": "gargalo",
            "prioridade": "alta" if setor_info.quantidade > 20 else "media",
            "setor": setor_info.setor_atual,
            "quantidade_fichas": setor_info.quantidade,
            "mensagem": f"Gargalo detectado em {setor_info.setor_atual}: {setor_info.quantidade} fichas acumuladas"
        })

    # 3. Alertas de FILA EXCEDENTE (Regra dos 20 dias - ETAPA 8)
    # Calcular dias de fila por prestador
    prestadores_com_fila = db.query(
        Prestador.id,
        Prestador.nome,
        Prestador.capacidade_total,
        func.sum(Ficha.quantidade).label("total_em_producao")
    ).join(
        Ficha, Ficha.prestador_id == Prestador.id
    ).filter(
        Ficha.status == "em_producao",
        Prestador.status == "ativo",
        Prestador.capacidade_total > 0
    ).group_by(Prestador.id, Prestador.nome, Prestador.capacidade_total).all()

    for prestador_info in prestadores_com_fila:
        # Regra dos 20 dias: dias = total_em_producao / capacidade_por_dia
        dias_fila = prestador_info.total_em_producao / prestador_info.capacidade_total

        if dias_fila > 20:
            alertas["fila_excedente"].append({
                "tipo": "fila_excedente",
                "prioridade": "alta",
                "prestador_id": prestador_info.id,
                "prestador_nome": prestador_info.nome,
                "dias_fila": round(dias_fila, 1),
                "capacidade_diaria": prestador_info.capacidade_total,
                "total_em_producao": prestador_info.total_em_producao,
                "mensagem": f"Prestador {prestador_info.nome} com {round(dias_fila, 1)} dias de fila (>20 dias). Sugerir redistribuição."
            })

    # 4. Alertas de RISCO DE PARADA (ETAPA 7 - Motor de Abastecimento)
    # Simplificado: verifica se produção recente está abaixo do esperado
    data_limite = agora - timedelta(days=3)
    
    producao_recente = db.query(
        func.sum(ProducaoDiaria.quantidade).label("total")
    ).filter(
        ProducaoDiaria.data >= data_limite.date()
    ).scalar() or 0

    # Se produção média diária estiver muito baixa
    media_diaria = producao_recente / 3
    if media_diaria < 50:  # Threshold exemplo
        alertas["risco_parada"].append({
            "tipo": "risco_parada",
            "prioridade": "critica",
            "media_diaria": round(media_diaria, 1),
            "mensagem": f"Produção média diária ({round(media_diaria, 1)}) abaixo do esperado. Risco de parada."
        })

    # Contar total de alertas
    total_alertas = sum(len(v) for v in alertas.values())

    return {
        "data_geracao": agora,
        "total_alertas": total_alertas,
        "alertas": alertas,
        "resumo": {
            "atrasos": len(alertas["atraso"]),
            "gargalos": len(alertas["gargalo"]),
            "filas_excedentes": len(alertas["fila_excedente"]),
            "riscos_parada": len(alertas["risco_parada"])
        }
    }


@router.get("/atrasos")
def alertas_atraso(db: Session = Depends(get_db)):
    """
    Retorna apenas alertas de atraso
    """
    agora = datetime.utcnow()

    fichas_atrasadas = db.query(Ficha).filter(
        Ficha.status == "em_producao",
        Ficha.data_previsao_entrega < agora,
        Ficha.data_previsao_entrega != None
    ).all()

    return [
        {
            "ficha_id": f.id,
            "numero_ficha": f.numero_ficha,
            "modelo": f.modelo,
            "quantidade": f.quantidade,
            "setor_atual": f.setor_atual,
            "previsao_entrega": f.data_previsao_entrega,
            "dias_atraso": (agora - f.data_previsao_entrega).days
        }
        for f in fichas_atrasadas
    ]


@router.get("/gargalos")
def alertas_gargalos(db: Session = Depends(get_db)):
    """
    Retorna apenas alertas de gargalo
    """
    contagem_setores = db.query(
        Ficha.setor_atual,
        func.count(Ficha.id).label("quantidade")
    ).filter(
        Ficha.status == "em_producao"
    ).group_by(Ficha.setor_atual).all()

    return [
        {
            "setor": s.setor_atual,
            "quantidade_fichas": s.quantidade,
            "nivel": "critico" if s.quantidade > 20 else "atencao" if s.quantidade > 10 else "normal"
        }
        for s in contagem_setores
    ]


@router.get("/fila-excedente")
def alertas_fila_excedente(db: Session = Depends(get_db)):
    """
    Retorna alertas baseados na Regra dos 20 Dias (ETAPA 8)
    
    Identifica prestadores com fila superior a 20 dias de produção
    """
    agora = datetime.utcnow()

    prestadores_com_fila = db.query(
        Prestador.id,
        Prestador.nome,
        Prestador.capacidade_total,
        func.sum(Ficha.quantidade).label("total_em_producao")
    ).join(
        Ficha, Ficha.prestador_id == Prestador.id
    ).filter(
        Ficha.status == "em_producao",
        Prestador.status == "ativo",
        Prestador.capacidade_total > 0
    ).group_by(Prestador.id, Prestador.nome, Prestador.capacidade_total).all()

    resultado = []
    for p in prestadores_com_fila:
        dias_fila = p.total_em_producao / p.capacidade_total
        if dias_fila > 20:
            resultado.append({
                "prestador_id": p.id,
                "prestador_nome": p.nome,
                "capacidade_diaria": p.capacidade_total,
                "total_em_producao": p.total_em_producao,
                "dias_fila": round(dias_fila, 1),
                "sugestao": "Redistribuir produção para outros prestadores"
            })

    return resultado


@router.get("/sugestoes")
def sugestoes_automaticas(db: Session = Depends(get_db)):
    """
    **ETAPA 9 - BALANCEAMENTO AUTOMÁTICO**
    
    Gera sugestões automáticas baseadas nos alertas
    
    Para cada problema detectado, sugere ações corretivas
    """
    sugestoes = []

    # Verificar filas excedentes e sugerir redistribuição
    prestadores_com_fila = db.query(
        Prestador.id,
        Prestador.nome,
        Prestador.capacidade_total,
        func.sum(Ficha.quantidade).label("total_em_producao")
    ).join(
        Ficha, Ficha.prestador_id == Prestador.id
    ).filter(
        Ficha.status == "em_producao",
        Prestador.status == "ativo",
        Prestador.capacidade_total > 0
    ).group_by(Prestador.id, Prestador.nome, Prestador.capacidade_total).all()

    # Encontrar prestadores com capacidade ociosa
    prestadores_ociosos = []
    for p in prestadores_com_fila:
        dias_fila = p.total_em_producao / p.capacidade_total
        if dias_fila < 10:  # Menos de 10 dias de fila = capacidade disponível
            prestadores_ociosos.append(p)

    # Gerar sugestões de redistribuição
    for p_sobrecarregado in prestadores_com_fila:
        dias_fila = p_sobrecarregado.total_em_producao / p_sobrecarregado.capacidade_total

        if dias_fila > 20 and prestadores_ociosos:
            # Sugerir prestador alternativo
            melhor_opcao = min(prestadores_ociosos, key=lambda x: x.total_em_producao / x.capacidade_total if x.capacidade_total > 0 else float('inf'))

            sugestoes.append({
                "tipo": "redistribuicao",
                "prioridade": "alta",
                "origem": {
                    "prestador_id": p_sobrecarregado.id,
                    "prestador_nome": p_sobrecarregado.nome,
                    "dias_fila": round(dias_fila, 1)
                },
                "destino_sugerido": {
                    "prestador_id": melhor_opcao.id,
                    "prestador_nome": melhor_opcao.nome,
                    "capacidade_disponivel": melhor_opcao.capacidade_total
                },
                "acao": f"Transferir parte da produção de {p_sobrecarregado.nome} para {melhor_opcao.nome}"
            })

    return {
        "data_geracao": datetime.utcnow(),
        "sugestoes": sugestoes,
        "total_sugestoes": len(sugestoes)
    }
