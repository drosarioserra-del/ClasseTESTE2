"""
Serviço de Importação de CSV do ERP
Responsável por ler e processar arquivos CSV do sistema ERP
"""
import csv
import io
from sqlalchemy.orm import Session
from typing import List, Dict, Optional
from datetime import datetime
from app.models.ficha import Ficha
from app.models.movimentacao import Movimentacao
from app.models.prestador import Prestador


class ImportacaoService:
    """
    Serviço para importação de dados do ERP via CSV
    ETAPA 4 - Importação do CSV do ERP
    """

    # Mapeamento de colunas do CSV para setores
    SETORES_MAPEAMENTO = {
        "data_corte": "Corte",
        "data_costura": "Costura",
        "data_acabamento": "Acabamento",
        "data_qualidade": "Controle Qualidade",
        "data_expedicao": "Expedição"
    }

    def __init__(self, db: Session):
        self.db = db

    def parse_csv(self, arquivo_conteudo: bytes) -> List[Dict]:
        """
        Lê o conteúdo do arquivo CSV e retorna lista de dicionários
        """
        decoded_content = arquivo_conteudo.decode('utf-8')
        reader = csv.DictReader(io.StringIO(decoded_content))
        return list(reader)

    def detectar_setor_atual(self, linha: Dict) -> tuple[Optional[str], Optional[datetime]]:
        """
        Detecta o setor atual baseado na última data preenchida no CSV
        
        Lógica:
        1. Itera sobre todas as colunas de data dos setores
        2. Verifica quais estão preenchidas (não vazias)
        3. Retorna o setor com a data mais recente
        
        ETAPA 4 - Explicação detalhada:
        O CSV do ERP contém colunas como:
        - ficha: número da ficha
        - modelo: modelo da bolsa
        - quantidade: quantidade de bolsas
        - data_corte: data de início/fim do corte
        - data_costura: data de início/fim da costura
        - data_acabamento: data de início/fim do acabamento
        - etc.
        
        Para detectar o setor atual:
        1. Parseamos todas as datas presentes
        2. Identificamos a data mais recente
        3. O setor correspondente a essa data é o setor atual
        4. Se há data de expedição, ficha está concluída
        """
        setor_atual = None
        data_mais_recente = None

        for coluna, setor in self.SETORES_MAPEAMENTO.items():
            if coluna in linha and linha[coluna]:
                try:
                    # Tentar parsear data em diferentes formatos
                    data_str = linha[coluna].strip()
                    if not data_str:
                        continue

                    # Formatos comuns de data
                    for formato in ["%Y-%m-%d", "%d/%m/%Y", "%Y-%m-%d %H:%M:%S"]:
                        try:
                            data = datetime.strptime(data_str, formato)
                            break
                        except ValueError:
                            continue
                    else:
                        continue

                    # Atualizar se esta data for mais recente
                    if data_mais_recente is None or data > data_mais_recente:
                        data_mais_recente = data
                        setor_atual = setor

                except Exception as e:
                    # Ignorar erros de parse de data
                    print(f"Erro ao parsear data em {coluna}: {e}")
                    continue

        return setor_atual, data_mais_recente

    def importar_fichas_do_csv(self, arquivo_conteudo: bytes) -> Dict:
        """
        Processa arquivo CSV e importa/atualiza fichas no banco
        
        Para cada linha do CSV:
        1. Identificar setor atual (última data preenchida)
        2. Salvar ou atualizar ficha
        3. Registrar movimentações por setor
        """
        linhas = self.parse_csv(arquivo_conteudo)

        resultados = {
            "fichas_importadas": 0,
            "fichas_atualizadas": 0,
            "movimentacoes_registradas": 0,
            "erros": []
        }

        for i, linha in enumerate(linhas):
            try:
                # Extrair dados básicos
                numero_ficha = linha.get("ficha", "").strip()
                modelo = linha.get("modelo", "").strip()
                quantidade_str = linha.get("quantidade", "0").strip()

                if not numero_ficha:
                    resultados["erros"].append(f"Linha {i+1}: Número da ficha não informado")
                    continue

                try:
                    quantidade = int(quantidade_str)
                except ValueError:
                    quantidade = 0

                # Detectar setor atual
                setor_atual, data_ultima = self.detectar_setor_atual(linha)

                # Determinar status
                if setor_atual == "Expedição":
                    status = "concluida"
                elif setor_atual:
                    status = "em_producao"
                else:
                    status = "aguardando_inicio"

                # Buscar ficha existente ou criar nova
                ficha = self.db.query(Ficha).filter(
                    Ficha.numero_ficha == numero_ficha
                ).first()

                if ficha:
                    # Atualizar ficha existente
                    ficha.modelo = modelo or ficha.modelo
                    ficha.quantidade = quantidade or ficha.quantidade
                    ficha.setor_atual = setor_atual
                    ficha.status = status
                    resultados["fichas_atualizadas"] += 1
                else:
                    # Criar nova ficha
                    ficha = Ficha(
                        numero_ficha=numero_ficha,
                        modelo=modelo,
                        quantidade=quantidade,
                        setor_atual=setor_atual,
                        status=status,
                        data_inicio=data_ultima or datetime.utcnow()
                    )
                    self.db.add(ficha)
                    resultados["fichas_importadas"] += 1

                self.db.flush()  # Obter ID da ficha antes de commit

                # Registrar movimentações para cada setor com data
                for coluna, setor in self.SETORES_MAPEAMENTO.items():
                    if coluna in linha and linha[coluna]:
                        data_str = linha[coluna].strip()
                        if not data_str:
                            continue

                        # Parsear data
                        try:
                            for formato in ["%Y-%m-%d", "%d/%m/%Y", "%Y-%m-%d %H:%M:%S"]:
                                try:
                                    data_setor = datetime.strptime(data_str, formato)
                                    break
                                except ValueError:
                                    continue
                            else:
                                continue
                        except:
                            continue

                        # Verificar se movimentação já existe
                        mov_existente = self.db.query(Movimentacao).filter(
                            Movimentacao.ficha_id == ficha.id,
                            Movimentacao.setor == setor
                        ).first()

                        if not mov_existente:
                            # Criar movimentação
                            movimentacao = Movimentacao(
                                ficha_id=ficha.id,
                                setor=setor,
                                data_entrada=data_setor,
                                data_saida=None  # Será preenchida se houver próximo setor
                            )
                            self.db.add(movimentacao)
                            resultados["movimentacoes_registradas"] += 1

                self.db.commit()

            except Exception as e:
                self.db.rollback()
                resultados["erros"].append(f"Linha {i+1}: {str(e)}")

        return resultados

    def validar_csv(self, arquivo_conteudo: bytes) -> Dict:
        """
        Valida estrutura do arquivo CSV antes de importar
        """
        try:
            linhas = self.parse_csv(arquivo_conteudo)

            if not linhas:
                return {"valido": False, "erro": "Arquivo CSV vazio"}

            # Verificar colunas obrigatórias
            colunas_obrigatorias = ["ficha", "modelo", "quantidade"]
            primeira_linha = linhas[0]

            colunas_faltantes = [
                col for col in colunas_obrigatorias
                if col not in primeira_linha
            ]

            if colunas_faltantes:
                return {
                    "valido": False,
                    "erro": f"Colunas faltantes: {', '.join(colunas_faltantes)}"
                }

            return {
                "valido": True,
                "linhas": len(linhas),
                "colunas": list(primeira_linha.keys())
            }

        except Exception as e:
            return {"valido": False, "erro": str(e)}
