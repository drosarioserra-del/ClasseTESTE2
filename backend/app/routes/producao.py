"""
Rotas da API para Produção Diária
Endpoints para registro e consulta de produção dos prestadores
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import date, timedelta
from app.database import get_db
from app.models.producao_diaria import ProducaoDiaria
from app.models.prestador import Prestador
from app.schemas.producao import (
    ProducaoDiariaCreate,
    ProducaoDiariaResponse,
    ProducaoConsolidada
)

router = APIRouter()


@router.post("/", response_model=ProducaoDiariaResponse, status_code=201)
def registrar_producao(
    dados: ProducaoDiariaCreate,
    db: Session = Depends(get_db)
):
    """
    Registra produção diária de um prestador
    
    - **prestador_id**: ID do prestador (obrigatório)
    - **modelo**: Modelo produzido (obrigatório)
    - **quantidade**: Quantidade produzida (obrigatório)
    - **data**: Data da produção (obrigatório)
    """
    # Verificar se prestador existe
    prestador = db.query(Prestador).filter(Prestador.id == dados.prestador_id).first()
    if not prestador:
        raise HTTPException(status_code=404, detail="Prestador não encontrado")

    # Criar registro
    producao = ProducaoDiaria(**dados.model_dump())
    db.add(producao)
    db.commit()
    db.refresh(producao)

    return producao


@router.get("/", response_model=List[ProducaoDiariaResponse])
def listar_producao(
    prestador_id: Optional[int] = Query(None, description="Filtrar por prestador"),
    data_inicio: Optional[date] = Query(None, description="Data inicial"),
    data_fim: Optional[date] = Query(None, description="Data final"),
    modelo: Optional[str] = Query(None, description="Filtrar por modelo"),
    db: Session = Depends(get_db)
):
    """
    Lista registros de produção
    
    Filtros opcionais:
    - **prestador_id**: ID do prestador
    - **data_inicio**: Data inicial do período
    - **data_fim**: Data final do período
    - **modelo**: Modelo da bolsa
    """
    query = db.query(ProducaoDiaria)

    if prestador_id:
        query = query.filter(ProducaoDiaria.prestador_id == prestador_id)
    if data_inicio:
        query = query.filter(ProducaoDiaria.data >= data_inicio)
    if data_fim:
        query = query.filter(ProducaoDiaria.data <= data_fim)
    if modelo:
        query = query.filter(ProducaoDiaria.modelo == modelo)

    return query.order_by(ProducaoDiaria.data.desc()).all()


@router.get("/prestador/{prestador_id}", response_model=List[ProducaoConsolidada])
def producao_por_prestador(
    prestador_id: int,
    dias: int = Query(7, ge=1, le=90, description="Período em dias"),
    db: Session = Depends(get_db)
):
    """
    Retorna produção consolidada de um prestador
    
    Agrupa produção por modelo no período especificado
    """
    data_inicio = date.today() - timedelta(days=dias)

    producoes = db.query(ProducaoDiaria).filter(
        ProducaoDiaria.prestador_id == prestador_id,
        ProducaoDiaria.data >= data_inicio
    ).all()

    if not producoes:
        return []

    # Consolidar por modelo
    consolidado = {}
    for prod in producoes:
        if prod.modelo not in consolidado:
            consolidado[prod.modelo] = {
                "total": 0,
                "dias": set()
            }
        consolidado[prod.modelo]["total"] += prod.quantidade
        consolidado[prod.modelo]["dias"].add(prod.data)

    prestador = db.query(Prestador).filter(Prestador.id == prestador_id).first()
    total_geral = sum(p["total"] for p in consolidado.values())
    total_dias = len(set().union(*[p["dias"] for p in consolidado.values()]))

    return [
        {
            "prestador_id": prestador_id,
            "nome_prestador": prestador.nome if prestador else "Desconhecido",
            "modelo": modelo,
            "total_produzido": dados["total"],
            "dias_trabalhados": len(dados["dias"]),
            "media_diaria": round(dados["total"] / len(dados["dias"]), 2) if dados["dias"] else 0,
            "modelos_produzidos": list(consolidado.keys())
        }
        for modelo, dados in consolidado.items()
    ]


@router.get("/resumo/diario")
def resumo_diario(
    data: date = Query(default_factory=date.today),
    db: Session = Depends(get_db)
):
    """
    Retorna resumo da produção de um dia específico
    """
    producoes = db.query(ProducaoDiaria).filter(
        ProducaoDiaria.data == data
    ).all()

    total = sum(p.quantidade for p in producoes)
    prestadores_ativos = len(set(p.prestador_id for p in producoes))
    modelos = list(set(p.modelo for p in producoes))

    return {
        "data": data,
        "total_produzido": total,
        "prestadores_ativos": prestadores_ativos,
        "modelos_produzidos": modelos,
        "registros": len(producões)
    }


@router.get("/resumo/periodo")
def resumo_periodo(
    dias: int = Query(30, ge=1, le=365, description="Período em dias"),
    db: Session = Depends(get_db)
):
    """
    Retorna resumo da produção em um período
    """
    data_inicio = date.today() - timedelta(days=dias)

    producoes = db.query(ProducaoDiaria).filter(
        ProducaoDiaria.data >= data_inicio
    ).all()

    total = sum(p.quantidade for p in producoes)
    prestadores = len(set(p.prestador_id for p in producoes))
    modelos = list(set(p.modelo for p in producoes))

    # Produção média diária
    dias_com_producao = len(set(p.data for p in producoes))
    media_diaria = round(total / dias_com_producao, 2) if dias_com_producao > 0 else 0

    return {
        "periodo_dias": dias,
        "data_inicio": data_inicio,
        "data_fim": date.today(),
        "total_produzido": total,
        "media_diaria": media_diaria,
        "prestadores_ativos": prestadores,
        "modelos_produzidos": modelos,
        "dias_com_producao": dias_com_producao
    }
