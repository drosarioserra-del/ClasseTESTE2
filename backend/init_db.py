#!/usr/bin/env python3
"""
Script de inicialização do banco de dados
Cria todas as tabelas necessárias no PostgreSQL
"""
import sys
from app.database import engine, Base
from app.models import prestador, produtividade, ficha, movimentacao, producao_diaria


def criar_tabelas():
    """Cria todas as tabelas no banco de dados"""
    print("=" * 60)
    print("Sistema de Gestão de Produção - Fábrica de Bolsas")
    print("=" * 60)
    print("\n📦 Criando tabelas no banco de dados...\n")

    try:
        # Criar todas as tabelas definidas nos models
        Base.metadata.create_all(bind=engine)

        print("✅ Tabelas criadas com sucesso!")
        print("\nTabelas criadas:")
        print("  - prestadores")
        print("  - produtividade_por_modelo")
        print("  - fichas")
        print("  - movimentacoes")
        print("  - producao_diaria")
        print("\n" + "=" * 60)
        print("Banco de dados pronto para uso!")
        print("=" * 60)
        return True

    except Exception as e:
        print(f"\n❌ Erro ao criar tabelas: {e}")
        print("\nVerifique:")
        print("  1. Se o arquivo .env está configurado corretamente")
        print("  2. Se a URL do banco de dados está correta")
        print("  3. Se há conexão com o servidor PostgreSQL")
        return False


if __name__ == "__main__":
    sucesso = criar_tabelas()
    sys.exit(0 if sucesso else 1)
