"""
Rotas da API para Fichas de Produção
Endpoints para gestão de fichas e movimentações
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.database import get_db
from app.services.ficha_service import FichaService
from app.schemas.ficha import (
    FichaCreate,
    FichaUpdate,
    FichaResponse,
    FichaComDetalhes
)

router = APIRouter()


@router.post("/", response_model=FichaResponse, status_code=201)
def criar_ficha(
    dados: FichaCreate,
    db: Session = Depends(get_db)
):
    """
    Cria uma nova ficha de produção
    
    - **numero_ficha**: Número único da ficha (obrigatório)
    - **modelo**: Modelo da bolsa (obrigatório)
    - **quantidade**: Quantidade de bolsas (obrigatório)
    - **setor_atual**: Setor onde inicia a produção
    - **status**: Status inicial (padrão: em_producao)
    """
    service = FichaService(db)
    try:
        return service.criar_ficha(dados)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/", response_model=List[FichaResponse])
def listar_fichas(
    status: Optional[str] = Query(None, description="Filtrar por status"),
    setor: Optional[str] = Query(None, description="Filtrar por setor"),
    modelo: Optional[str] = Query(None, description="Filtrar por modelo"),
    db: Session = Depends(get_db)
):
    """
    Lista todas as fichas de produção
    
    Filtros opcionais:
    - **status**: em_producao, concluida, atrasada, parada
    - **setor**: Nome do setor atual
    - **modelo**: Modelo da bolsa
    """
    service = FichaService(db)
    return service.listar_fichas(status=status, setor=setor, modelo=modelo)


@router.get("/{ficha_id}", response_model=FichaComDetalhes)
def buscar_ficha(
    ficha_id: int,
    db: Session = Depends(get_db)
):
    """
    Busca detalhes completos de uma ficha
    
    Inclui movimentações por setor e previsões
    """
    service = FichaService(db)
    ficha = service.buscar_ficha(ficha_id)

    if not ficha:
        raise HTTPException(status_code=404, detail="Ficha não encontrada")

    # Calcular tempo no setor atual e previsão
    tempo_restante = service.calcular_tempo_restante_ficha(ficha)
    previsao = service.prever_entrega(ficha)

    return {
        **vars(ficha),
        "tempo_no_setor_atual": tempo_restante,
        "previsao_entrega": previsao
    }


@router.put("/{ficha_id}", response_model=FichaResponse)
def atualizar_ficha(
    ficha_id: int,
    dados: FichaUpdate,
    db: Session = Depends(get_db)
):
    """
    Atualiza dados de uma ficha
    
    Campos opcionais - apenas informados serão atualizados
    """
    service = FichaService(db)
    ficha = service.atualizar_ficha(ficha_id, dados)

    if not ficha:
        raise HTTPException(status_code=404, detail="Ficha não encontrada")

    return ficha


@router.post("/{ficha_id}/movimentar/{setor}")
def movimentar_ficha(
    ficha_id: int,
    setor: str,
    db: Session = Depends(get_db)
):
    """
    Registra movimentação de ficha para um novo setor
    
    Automaticamente registra saída do setor anterior
    """
    service = FichaService(db)
    ficha = service.buscar_ficha(ficha_id)

    if not ficha:
        raise HTTPException(status_code=404, detail="Ficha não encontrada")

    movimentacao = service.registrar_entrada_setor(ficha_id, setor)

    return {
        "mensagem": f"Ficha movimentada para {setor}",
        "movimentacao": {
            "id": movimentacao.id,
            "ficha_id": movimentacao.ficha_id,
            "setor": movimentacao.setor,
            "data_entrada": movimentacao.data_entrada
        }
    }


@router.post("/{ficha_id}/finalizar")
def finalizar_ficha(
    ficha_id: int,
    db: Session = Depends(get_db)
):
    """
    Marca ficha como concluída
    
    Registra saída do último setor e muda status para 'concluida'
    """
    service = FichaService(db)
    ficha = service.finalizar_ficha(ficha_id)

    if not ficha:
        raise HTTPException(status_code=404, detail="Ficha não encontrada")

    return {"mensagem": "Ficha finalizada com sucesso", "ficha_id": ficha_id}


@router.get("/setores/resumo")
def resumo_por_setor(db: Session = Depends(get_db)):
    """
    Retorna quantidade de fichas em cada setor
    
    Útil para identificar gargalos
    """
    service = FichaService(db)
    return service.get_fichas_por_setor()


@router.get("/{ficha_id}/previsao")
def calcular_previsao_entrega(
    ficha_id: int,
    db: Session = Depends(get_db)
):
    """
    Calcula previsão de entrega para uma ficha específica
    
    Baseado no tempo médio histórico por setor
    """
    service = FichaService(db)
    ficha = service.buscar_ficha(ficha_id)

    if not ficha:
        raise HTTPException(status_code=404, detail="Ficha não encontrada")

    tempo_restante = service.calcular_tempo_restante_ficha(ficha)
    previsao = service.prever_entrega(ficha)

    return {
        "ficha_id": ficha_id,
        "setor_atual": ficha.setor_atual,
        "tempo_restante": tempo_restante,
        "previsao_entrega": previsao
    }
