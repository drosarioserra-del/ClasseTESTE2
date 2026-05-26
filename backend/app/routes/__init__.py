# Rotas da API
from app.routes.prestadores import router as prestadores_router
from app.routes.fichas import router as fichas_router
from app.routes.producao import router as producao_router
from app.routes.importar import router as importar_router
from app.routes.dashboard import router as dashboard_router
from app.routes.alertas import router as alertas_router

__all__ = [
    "prestadores_router",
    "fichas_router",
    "producao_router",
    "importar_router",
    "dashboard_router",
    "alertas_router"
]
