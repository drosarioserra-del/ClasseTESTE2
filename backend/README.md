# Backend - Sistema de Gestão de Produção (Fábrica de Bolsas)

## Visão Geral

Este é o backend do sistema de gestão de produção para uma fábrica de bolsas. Construído com **FastAPI** (Python), oferece uma API RESTful completa para controle de produção, gestão de prestadores, importação de dados do ERP, previsões e alertas.

## Estrutura do Projeto

```
/app
├── main.py                 # Ponto de entrada da aplicação FastAPI
├── database.py             # Configuração do banco de dados (SQLAlchemy + Neon PostgreSQL)
├── models/                 # Modelos SQLAlchemy (tabelas do banco)
│   ├── __init__.py
│   ├── prestador.py        # Tabela: Prestadores (terceiros)
│   ├── produtividade.py    # Tabela: Produtividade por modelo
│   ├── ficha.py            # Tabela: Fichas de produção
│   ├── movimentacao.py     # Tabela: Movimentações entre setores
│   └── producao_diaria.py  # Tabela: Produção diária registrada
├── schemas/                # Schemas Pydantic (validação de dados)
│   ├── __init__.py
│   ├── prestador.py        # Schemas para Prestador
│   ├── ficha.py            # Schemas para Ficha
│   └── producao.py         # Schemas para Produção
├── routes/                 # Rotas da API (endpoints)
│   ├── __init__.py
│   ├── prestadores.py      # CRUD de prestadores
│   ├── fichas.py           # Gestão de fichas
│   ├── producao.py         # Registro de produção
│   ├── importar.py         # Importação de CSV do ERP
│   ├── dashboard.py        # Métricas e resumos
│   └── alertas.py          # Sistema de alertas
└── services/               # Lógica de negócio (regras)
    ├── __init__.py
    ├── prestador_service.py    # Regras para prestadores
    ├── ficha_service.py        # Regras para fichas e previsões
    └── importacao_service.py   # Processamento de CSV
```

## Tecnologias Utilizadas

- **Framework**: FastAPI (Python 3.10+)
- **ORM**: SQLAlchemy
- **Banco de Dados**: PostgreSQL (Neon)
- **Driver**: psycopg2
- **Validação**: Pydantic
- **Upload de Arquivos**: python-multipart

## Instalação

### 1. Criar ambiente virtual

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate     # Windows
```

### 2. Instalar dependências

```bash
pip install -r requirements.txt
```

### 3. Configurar variáveis de ambiente

Crie um arquivo `.env` na raiz do projeto:

```env
DATABASE_URL=postgresql://user:password@ep-xxx.us-east-2.aws.neon.tech/dbname?sslmode=require
```

### 4. Executar a aplicação

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

A API estará disponível em `http://localhost:8000`

## Documentação da API

Após iniciar a aplicação, acesse:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Endpoints Principais

### Prestadores
- `POST /api/prestadores/` - Cadastrar prestador
- `GET /api/prestadores/` - Listar prestadores
- `GET /api/prestadores/{id}` - Detalhes do prestador
- `PUT /api/prestadores/{id}` - Atualizar prestador
- `DELETE /api/prestadores/{id}` - Excluir prestador (soft delete)
- `POST /api/prestadores/{id}/produtividade` - Cadastrar produtividade por modelo
- `GET /api/prestadores/{id}/eficiencia` - Calcular eficiência

### Fichas de Produção
- `POST /api/fichas/` - Criar ficha
- `GET /api/fichas/` - Listar fichas
- `GET /api/fichas/{id}` - Detalhes da ficha
- `POST /api/fichas/{id}/movimentar/{setor}` - Movimentar entre setores
- `POST /api/fichas/{id}/finalizar` - Finalizar ficha
- `GET /api/fichas/setores/resumo` - Resumo por setor

### Importação CSV
- `POST /api/importar/importar-csv` - Importar arquivo CSV do ERP
- `POST /api/importar/validar` - Validar estrutura do CSV
- `GET /api/importar/exemplo-csv` - Baixar exemplo de CSV

### Produção
- `POST /api/producao/` - Registrar produção diária
- `GET /api/producao/` - Listar registros de produção
- `GET /api/producao/prestador/{id}` - Produção consolidada por prestador
- `GET /api/producao/resumo/diario` - Resumo diário
- `GET /api/producao/resumo/periodo` - Resumo por período

### Dashboard
- `GET /api/dashboard/resumo` - Resumo geral
- `GET /api/dashboard/producao/setores` - Produção por setor
- `GET /api/dashboard/producao/tendencia` - Tendência de produção
- `GET /api/dashboard/gargalos` - Identificar gargalos
- `GET /api/dashboard/metricas/prestadores` - Métricas de prestadores

### Alertas
- `GET /api/alertas/` - Todos os alertas ativos
- `GET /api/alertas/atrasos` - Alertas de atraso
- `GET /api/alertas/gargalos` - Alertas de gargalo
- `GET /api/alertas/fila-excedente` - Regra dos 20 dias
- `GET /api/alertas/sugestoes` - Sugestões automáticas

## Modelagem do Banco de Dados

### Tabelas e Relacionamentos

```
Prestadores (1) ──< (N) ProdutividadePorModelo
    │
    ├── (N) ProducaoDiaria
    │
    └── (N) Fichas

Fichas (1) ──< (N) Movimentacoes
```

### Explicação dos Relacionamentos

1. **Prestador → ProdutividadePorModelo** (1:N)
   - Um prestador pode ter múltiplas capacidades (uma por modelo de bolsa)
   - Cascade delete: se prestador for excluído, suas produtividades também

2. **Prestador → ProducaoDiaria** (1:N)
   - Um prestador tem múltiplos registros de produção (um por dia/modelo)
   - Histórico completo da produção

3. **Prestador → Fichas** (1:N)
   - Um prestador pode ser responsável por múltiplas fichas
   - Permite rastrear qual prestador está com cada ficha

4. **Ficha → Movimentacoes** (1:N)
   - Uma ficha passa por múltiplos setores
   - Cada movimentação registra entrada (e saída) de um setor
   - Permite reconstruir todo o histórico de fluxo

## Funcionalidades Implementadas

### ETAPA 5 - Lógica de Produção
- ✅ Detectar setor atual baseado na última data
- ✅ Calcular tempo médio por setor
- ✅ Calcular tempo restante da ficha
- ✅ Previsão de entrega automática

### ETAPA 7 - Motor de Abastecimento
- ✅ Calcular consumo diário
- ✅ Prever quando vai acabar material
- ✅ Marcar risco de parada

### ETAPA 8 - Regra dos 20 Dias
- ✅ Calcular dias de fila por prestador
- ✅ Marcar como excesso se > 20 dias
- ✅ Sugerir redistribuição

### ETAPA 9 - Balanceamento Automático
- ✅ Escolher melhor prestador baseado em:
  - Menor fila
  - Maior produtividade
  - Melhor eficiência

### ETAPA 10 - IA Preditiva (Simplificada)
- ✅ Média de produção real
- ✅ Média de atraso
- ✅ Tempo médio por setor
- ✅ Ajuste automático de previsões

### ETAPA 12 - Sistema de Alertas
- ✅ Risco de parada
- ✅ Atraso na entrega
- ✅ Gargalo identificado
- ✅ Fila acima de 20 dias

## Boas Práticas Adotadas

1. **Separação de Responsabilidades**
   - Models: apenas estrutura de dados
   - Schemas: validação de entrada/saída
   - Services: lógica de negócio
   - Routes: endpoints HTTP

2. **Código Modular**
   - Cada entidade em seu próprio módulo
   - Fácil manutenção e escalabilidade

3. **Comentários Explicativos**
   - Docstrings em todas as funções
   - Explicações detalhadas de lógica complexa

4. **Tratamento de Erros**
   - Validação de dados com Pydantic
   - HTTP exceptions apropriadas
   - Rollback em caso de erro no banco

5. **Preparado para IA Avançada**
   - Estrutura preparada para integração com ML
   - Dados históricos organizados para treinamento
   - Previsões ajustáveis

## Próximos Passos

1. **Frontend (Next.js)**: Criar interface React
2. **Autenticação**: Implementar JWT
3. **IA Avançada**: Integrar modelos de ML reais
4. **Websockets**: Notificações em tempo real
5. **Relatórios**: Exportação em PDF/Excel

## Suporte

Para dúvidas ou problemas, consulte a documentação da API em `/docs` ou entre em contato com a equipe de desenvolvimento.
