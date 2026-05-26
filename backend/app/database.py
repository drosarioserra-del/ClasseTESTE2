"""
Configuração do banco de dados PostgreSQL (Neon)
Utiliza SQLAlchemy como ORM e psycopg2 como driver
"""
import os
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv

# Carregar variáveis de ambiente do arquivo .env
load_dotenv()

# URL de conexão com o banco de dados Neon PostgreSQL
# Formato: postgresql://user:password@host:port/database
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://user:password@ep-xxx.us-east-2.aws.neon.tech/dbname?sslmode=require"
)

# Criar engine de conexão com o banco
# pool_precheck=True garante que as conexões sejam válidas antes de usar
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    echo=False  # Setar True para ver SQL no console (debug)
)

# Criar sessão do banco de dados
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base para modelos ORM
Base = declarative_base()


def get_db():
    """
    Dependência para obter sessão do banco de dados.
    Garante que a sessão seja fechada após o uso.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
