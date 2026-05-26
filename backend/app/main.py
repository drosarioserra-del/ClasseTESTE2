"""
Configurações da aplicação FastAPI
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes import prestadores, fichas, producao, importar, dashboard, alertas

app = FastAPI(
    title="Sistema de Gestão de Produção - Fábrica de Bolsas",
    description="API para controle de produção, prestadores, fichas e previsões",
    version="1.0.0"
)

# Configurar CORS para permitir acesso do frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Em produção, especificar domínios permitidos
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Registrar rotas da API
app.include_router(prestadores.router, prefix="/api/prestadores", tags=["Prestadores"])
app.include_router(fichas.router, prefix="/api/fichas", tags=["Fichas"])
app.include_router(producao.router, prefix="/api/producao", tags=["Produção"])
app.include_router(importar.router, prefix="/api/importar", tags=["Importação"])
app.include_router(dashboard.router, prefix="/api/dashboard", tags=["Dashboard"])
app.include_router(alertas.router, prefix="/api/alertas", tags=["Alertas"])


@app.get("/")
def root():
    """Endpoint de saúde da API"""
    return {
        "status": "online",
        "sistema": "Gestão de Produção - Fábrica de Bolsas",
        "versao": "1.0.0"
    }


@app.get("/health")
def health_check():
    """Verifica se a API está respondendo"""
    return {"status": "healthy"}
