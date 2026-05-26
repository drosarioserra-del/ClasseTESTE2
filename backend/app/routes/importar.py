"""
Rotas da API para Importação de CSV do ERP
Endpoint para upload e processamento de arquivos CSV
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.importacao_service import ImportacaoService

router = APIRouter()


@router.post("/validar")
async def validar_csv(
    arquivo: UploadFile = File(..., description="Arquivo CSV do ERP"),
    db: Session = Depends(get_db)
):
    """
    Valida estrutura do arquivo CSV antes de importar
    
    Verifica:
    - Se o arquivo é um CSV válido
    - Se contém as colunas obrigatórias (ficha, modelo, quantidade)
    - Número de linhas
    
    Retorna informações sobre a estrutura do arquivo
    """
    # Verificar se é arquivo CSV
    if not arquivo.filename.endswith('.csv'):
        raise HTTPException(
            status_code=400,
            detail="Arquivo deve ser formato CSV"
        )

    conteudo = await arquivo.read()

    service = ImportacaoService(db)
    resultado = service.validar_csv(conteudo)

    if not resultado.get("valido"):
        raise HTTPException(
            status_code=400,
            detail=resultado.get("erro", "CSV inválido")
        )

    return {
        "mensagem": "CSV válido",
        "detalhes": resultado
    }


@router.post("/importar-csv")
async def importar_csv(
    arquivo: UploadFile = File(..., description="Arquivo CSV do ERP"),
    db: Session = Depends(get_db)
):
    """
    **ETAPA 4 - IMPORTAÇÃO DO CSV DO ERP**
    
    Endpoint principal para importação de dados do ERP.
    
    O arquivo CSV deve conter as seguintes colunas:
    - **ficha**: Número da ficha de produção
    - **modelo**: Modelo da bolsa
    - **quantidade**: Quantidade de bolsas
    - **data_corte**: Data do setor de corte (opcional)
    - **data_costura**: Data do setor de costura (opcional)
    - **data_acabamento**: Data do setor de acabamento (opcional)
    - **data_qualidade**: Data do controle qualidade (opcional)
    - **data_expedicao**: Data da expedição (opcional)
    
    **Como funciona:**
    
    1. **Leitura do arquivo**: O CSV é lido e parseado linha por linha
    
    2. **Detecção do setor atual**: Para cada ficha:
       - O sistema verifica todas as colunas de data
       - Identifica qual a data mais recente preenchida
       - O setor correspondente a essa data é considerado o setor atual
       - Exemplo: Se data_costura está preenchida e é a mais recente, 
         o setor atual é "Costura"
    
    3. **Salvar ou atualizar ficha**:
       - Se a ficha já existe (mesmo número), atualiza os dados
       - Se não existe, cria nova ficha no banco
    
    4. **Registrar movimentações**:
       - Para cada setor com data preenchida no CSV
       - Cria um registro na tabela de movimentações
       - Isso permite histórico completo do fluxo da ficha
    
    **Exemplo de CSV:**
    ```csv
    ficha,modelo,quantidade,data_corte,data_costura,data_acabamento,data_qualidade,data_expedicao
    F001,BolsaA,100,2024-01-01,2024-01-03,,,
    F002,BolsaB,50,2024-01-01,2024-01-02,2024-01-04,,
    ```
    
    No exemplo acima:
    - F001 está em Costura (última data: 2024-01-03)
    - F002 está em Acabamento (última data: 2024-01-04)
    """
    # Verificar se é arquivo CSV
    if not arquivo.filename.endswith('.csv'):
        raise HTTPException(
            status_code=400,
            detail="Arquivo deve ser formato CSV"
        )

    try:
        conteudo = await arquivo.read()

        service = ImportacaoService(db)
        resultado = service.importar_fichas_do_csv(conteudo)

        # Determinar status HTTP baseado nos resultados
        if resultado["erros"]:
            status_detail = f"{len(resultado['erros'])} erros encontrados"
        else:
            status_detail = "Importação concluída com sucesso"

        return {
            "mensagem": status_detail,
            "resumo": {
                "fichas_importadas": resultado["fichas_importadas"],
                "fichas_atualizadas": resultado["fichas_atualizadas"],
                "movimentacoes_registradas": resultado["movimentacoes_registradas"],
                "total_erros": len(resultado["erros"])
            },
            "erros": resultado["erros"][:10] if resultado["erros"] else []  # Mostrar apenas primeiros 10 erros
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Erro ao processar arquivo: {str(e)}"
        )


@router.get("/exemplo-csv")
def baixar_exemplo_csv():
    """
    Retorna exemplo de formato CSV esperado
    
    Útil para usuários entenderem estrutura necessária
    """
    exemplo = """ficha,modelo,quantidade,data_corte,data_costura,data_acabamento,data_qualidade,data_expedicao
F001,Bolsa Couro Premium,100,2024-01-15,2024-01-17,2024-01-19,2024-01-20,
F002,Bolsa Social Básica,200,2024-01-15,2024-01-16,2024-01-18,2024-01-19,2024-01-20
F003,Mochila Executiva,50,2024-01-16,2024-01-18,,,
F004,Bolsa Couro Premium,75,2024-01-16,,,,
"""
    return {
        "formato": "CSV com cabeçalho",
        "colunas_obrigatorias": ["ficha", "modelo", "quantidade"],
        "colunas_opcionais": [
            "data_corte",
            "data_costura",
            "data_acabamento",
            "data_qualidade",
            "data_expedicao"
        ],
        "exemplo": exemplo,
        "observacoes": [
            "Datas no formato YYYY-MM-DD ou DD/MM/YYYY",
            "Deixe colunas de data vazias se setor ainda não foi iniciado",
            "Última data preenchida determina o setor atual"
        ]
    }
