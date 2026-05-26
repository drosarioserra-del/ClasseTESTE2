# Schemas Pydantic para validação de dados
from app.schemas.prestador import (
    PrestadorBase,
    PrestadorCreate,
    PrestadorUpdate,
    PrestadorResponse,
    PrestadorComProdutividade
)
from app.schemas.ficha import (
    FichaBase,
    FichaCreate,
    FichaUpdate,
    MovimentacaoResponse,
    FichaResponse,
    FichaComDetalhes
)
from app.schemas.producao import (
    ProducaoDiariaBase,
    ProducaoDiariaCreate,
    ProducaoDiariaResponse,
    ProducaoConsolidada
)

__all__ = [
    "PrestadorBase",
    "PrestadorCreate",
    "PrestadorUpdate",
    "PrestadorResponse",
    "PrestadorComProdutividade",
    "FichaBase",
    "FichaCreate",
    "FichaUpdate",
    "MovimentacaoResponse",
    "FichaResponse",
    "FichaComDetalhes",
    "ProducaoDiariaBase",
    "ProducaoDiariaCreate",
    "ProducaoDiariaResponse",
    "ProducaoConsolidada"
]
