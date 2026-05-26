"""
Rotas da API para Prestadores
Endpoints para CRUD e operações com prestadores
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.database import get_db
from app.services.prestador_service import PrestadorService
from app.schemas.prestador import (
    PrestadorCreate,
    PrestadorUpdate,
    PrestadorResponse,
    PrestadorComProdutividade
)

router = APIRouter()


@router.post("/", response_model=PrestadorResponse, status_code=201)
def criar_prestador(
    dados: PrestadorCreate,
    db: Session = Depends(get_db)
):
    """
    Cadastra um novo prestador
    
    - **nome**: Nome do prestador (obrigatório)
    - **codigo**: Código único do prestador (obrigatório)
    - **telefone**: Telefone de contato
    - **endereco**: Endereço completo
    - **especialidade**: Especialidade (Corte, Costura, etc.)
    - **status**: Status (ativo, inativo, suspenso)
    - **quantidade_mesas**: Número de mesas de produção
    - **capacidade_total**: Capacidade diária em bolsas
    """
    service = PrestadorService(db)
    try:
        return service.criar_prestador(dados)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/", response_model=List[PrestadorResponse])
def listar_prestadores(
    status: Optional[str] = Query(None, description="Filtrar por status"),
    db: Session = Depends(get_db)
):
    """
    Lista todos os prestadores cadastrados
    
    Pode filtrar por status (ativo, inativo, suspenso)
    """
    service = PrestadorService(db)
    return service.listar_prestadores(status=status)


@router.get("/{prestador_id}", response_model=PrestadorComProdutividade)
def buscar_prestador(
    prestador_id: int,
    db: Session = Depends(get_db)
):
    """
    Busca detalhes de um prestador específico
    
    Retorna informações completas incluindo produtividade por modelo
    """
    service = PrestadorService(db)
    prestador = service.buscar_prestador(prestador_id)

    if not prestador:
        raise HTTPException(status_code=404, detail="Prestador não encontrado")

    # Calcular eficiência recente
    eficiencia = service.calcular_eficiencia(prestador_id, dias=7)

    return {
        **vars(prestador),
        "produtividade": prestador.produtividade,
        "eficiencia": eficiencia
    }


@router.put("/{prestador_id}", response_model=PrestadorResponse)
def atualizar_prestador(
    prestador_id: int,
    dados: PrestadorUpdate,
    db: Session = Depends(get_db)
):
    """
    Atualiza dados de um prestador
    
    Campos são opcionais - apenas os informados serão atualizados
    """
    service = PrestadorService(db)
    prestador = service.atualizar_prestador(prestador_id, dados)

    if not prestador:
        raise HTTPException(status_code=404, detail="Prestador não encontrado")

    return prestador


@router.delete("/{prestador_id}")
def excluir_prestador(
    prestador_id: int,
    db: Session = Depends(get_db)
):
    """
    Exclui um prestador (soft delete)
    
    Na verdade marca como inativo para manter histórico
    """
    service = PrestadorService(db)
    sucesso = service.excluir_prestador(prestador_id)

    if not sucesso:
        raise HTTPException(status_code=404, detail="Prestador não encontrado")

    return {"mensagem": "Prestador excluído com sucesso"}


@router.post("/{prestador_id}/produtividade")
def cadastrar_produtividade(
    prestador_id: int,
    modelo: str,
    bolsas_por_dia: int,
    db: Session = Depends(get_db)
):
    """
    Cadastra produtividade de um prestador para um modelo específico
    
    - **modelo**: Nome do modelo da bolsa
    - **bolsas_por_dia**: Quantidade que o prestador produz por dia deste modelo
    """
    service = PrestadorService(db)
    prestador = service.buscar_prestador(prestador_id)

    if not prestador:
        raise HTTPException(status_code=404, detail="Prestador não encontrado")

    produtividade = service.cadastrar_produtividade(
        prestador_id, modelo, bolsas_por_dia
    )

    return {
        "mensagem": "Produtividade cadastrada com sucesso",
        "dados": {
            "prestador_id": prestador_id,
            "modelo": modelo,
            "bolsas_por_dia": bolsas_por_dia
        }
    }


@router.get("/{prestador_id}/eficiencia")
def calcular_eficiencia(
    prestador_id: int,
    dias: int = Query(7, ge=1, le=90, description="Período em dias"),
    db: Session = Depends(get_db)
):
    """
    Calcula eficiência do prestador nos últimos dias
    
    Compara produção real com capacidade teórica
    """
    service = PrestadorService(db)
    return service.calcular_eficiencia(prestador_id, dias=dias)


@router.get("/fila/resumo")
def resumo_fila_prestadores(db: Session = Depends(get_db)):
    """
    Retorna resumo de fila de produção por prestador
    
    Usado para balanceamento de carga
    """
    service = PrestadorService(db)
    return service.get_prestadores_com_fila()
