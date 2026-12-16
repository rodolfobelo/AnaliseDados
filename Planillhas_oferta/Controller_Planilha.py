from Conexao import Conexao_Banco
from pathlib import Path
import pandas as pd
from decimal import Decimal, InvalidOperation


class Controller_Planilha:

    COLUNAS_OFERTA = {
        "SEGUNDA-FEIRA - CÓDIGO": "SEGUNDA",
        "TERÇA-FEIRA - CÓDIGO": "TERCA",
        "QUARTA-FEIRA - CÓDIGO": "QUARTA",
        "QUINTA-FEIRA - CÓDIGO": "QUINTA",
        "SEXTA-FEIRA - CÓDIGO": "SEXTA",
        "PROJETO - CÓDIGO": "PROJETO",
        "CÓDIGO ESTÁGIO": "ESTAGIO",
        "EAD - CÓDIGO": "EAD"
    }

    COLUNAS_ADICIONAIS_PERMITIDAS = [
        "PROJECAO_PERIODO_20271"
    ]

    # ==========================================
    # MÉTODO PRINCIPAL
    # ==========================================

    def inserir_planilha(self, df, simular=True):

        if df is None or df.empty:
            print("Nenhum registro disponível.")
            return False

        # ==========================================
        # 1. VALIDAR ESTRUTURA
        # ==========================================

        colunas_obrigatorias = [
            "RA",
            *self.COLUNAS_OFERTA.keys(),
            "NOME_ARQUIVO",
            "LINHA_EXCEL",
            "PERIODO_LETIVO"
        ]

        faltantes = [
            coluna for coluna in colunas_obrigatorias
            if coluna not in df.columns
        ]

        if faltantes:
            print(f"Colunas obrigatórias ausentes: {faltantes}")
            return False

        extras = [
            coluna for coluna in df.columns
            if coluna not in colunas_obrigatorias
            and coluna not in self.COLUNAS_ADICIONAIS_PERMITIDAS
        ]

        if extras:
            print(f"Colunas não esperadas: {extras}")
            return False

        df = df.drop(
            columns=self.COLUNAS_ADICIONAIS_PERMITIDAS,
            errors="ignore"
        )

        # ==========================================
        # 2. NORMALIZAR RA
        # ==========================================

        def normalizar_ra(valor, arquivo, linha_excel):

            if pd.isna(valor) or str(valor).strip() == "":
                raise ValueError(
                    f"RA ausente | Arquivo: {arquivo} "
                    f"| Linha: {linha_excel}"
                )

            return str(valor).strip()

        # ==========================================
        # 3. NORMALIZAR CÓDIGOS
        # ==========================================

        def normalizar_codigo(valor):

            if pd.isna(valor) or str(valor).strip() == "":
                return None

            try:
                numero = Decimal(str(valor).strip())

                if not numero.is_finite():
                    raise ValueError("Código não numérico.")

                if numero != numero.to_integral_value():
                    raise ValueError("Código precisa ser inteiro.")

                return int(numero)

            except (InvalidOperation, ValueError):
                raise ValueError(
                    f"Código de oferta inválido: {valor}"
                )

        # ==========================================
        # 4. PREPARAR REGISTROS
        # ==========================================

        registros = []

        try:

            for _, linha in df.iterrows():

                arquivo = str(linha["NOME_ARQUIVO"]).strip()
                linha_excel = linha["LINHA_EXCEL"]

                if pd.isna(linha_excel):
                    raise ValueError(
                        f"Linha Excel não identificada: {arquivo}"
                    )

                ra = normalizar_ra(
                    linha["RA"],
                    arquivo,
                    linha_excel
                )

                valor_periodo = linha["PERIODO_LETIVO"]

                if (
                    pd.isna(valor_periodo)
                    or str(valor_periodo).strip() == ""
                ):
                    raise ValueError(
                        f"Período ausente | Arquivo: {arquivo} "
                        f"| Linha: {linha_excel}"
                    )

                periodo = str(valor_periodo).strip()

                ofertas = {}

                for coluna_excel, coluna_sql in self.COLUNAS_OFERTA.items():

                    valor = linha[coluna_excel]

                    try:
                        ofertas[coluna_sql] = normalizar_codigo(valor)

                    except ValueError as erro:

                        raise ValueError(
                            f"\nDADO FORA DO PADRÃO"
                            f"\nArquivo: {arquivo}"
                            f"\nLinha Excel: {linha_excel}"
                            f"\nRA: {ra}"
                            f"\nColuna: {coluna_excel}"
                            f"\nValor: {valor}"
                            f"\nMotivo: {erro}"
                        )

                registros.append({
                    "RA": ra,
                    "PERIODO": periodo,
                    "ARQUIVO": arquivo,
                    "LINHA_EXCEL": linha_excel,
                    "OFERTAS": ofertas
                })

        except Exception as erro:

            print("\nERRO NA PREPARAÇÃO DOS DADOS")
            print(erro)
            return False

        # ==========================================
        # 5. VALIDAR PERÍODO
        # ==========================================

        periodos = {
            registro["PERIODO"]
            for registro in registros
        }

        if len(periodos) != 1:
            print("O lote contém mais de um período letivo.")
            return False

        periodo_atual = next(iter(periodos))

        # ==========================================
        # 6. CONECTAR AO SQL SERVER
        # ==========================================

        conexao = Conexao_Banco().conectar()

        if conexao is None:
            return False

        cursor = None

        try:

            cursor = conexao.cursor()

            # ==========================================
            # 7. CONSULTAR OFERTAS EXISTENTES
            # ==========================================

            sql_consulta = """
                SELECT
                    RA,
                    SEGUNDA,
                    TERCA,
                    QUARTA,
                    QUINTA,
                    SEXTA,
                    PROJETO,
                    ESTAGIO,
                    EAD,
                    NOME_PLANILHA
                FROM dbo.Z_MATRICULAS_OFERTA
                WHERE PERIODO_LETIVO = ?
            """

            cursor.execute(sql_consulta, periodo_atual)

            ofertas_encontradas = {}

            for linha in cursor.fetchall():

                ra_existente = str(linha[0]).strip()
                nome_arquivo = linha[9]

                for codigo in linha[1:9]:

                    if codigo is not None:

                        chave = (
                            ra_existente,
                            int(codigo),
                            periodo_atual
                        )

                        ofertas_encontradas[chave] = {
                            "ORIGEM": "SQL SERVER",
                            "ARQUIVO": (
                                str(nome_arquivo)
                                if nome_arquivo is not None
                                else "Não informado"
                            ),
                            "LINHA": "Não disponível"
                        }

            total_existentes_sql = len(ofertas_encontradas)

            # ==========================================
            # 8. ANALISAR DUPLICIDADES E NOVAS OFERTAS
            # ==========================================

            novos_registros = []

            relatorio_insercoes = []
            relatorio_duplicidades = []

            total_ofertas = 0
            duplicadas_sql = 0
            duplicadas_lote = 0
            total_ofertas_novas = 0

            for registro in registros:

                ra = registro["RA"]
                periodo = registro["PERIODO"]
                arquivo = registro["ARQUIVO"]
                linha_excel = registro["LINHA_EXCEL"]

                ofertas = registro["OFERTAS"]

                novas_ofertas = {}

                codigos_novos = []
                codigos_duplicados = []

                possui_oferta_nova = False

                for coluna_sql, codigo in ofertas.items():

                    if codigo is None:
                        novas_ofertas[coluna_sql] = None
                        continue

                    total_ofertas += 1

                    # CHAVE DE DUPLICIDADE
                    chave = (ra, codigo, periodo)

                    if chave in ofertas_encontradas:

                        novas_ofertas[coluna_sql] = None

                        origem = ofertas_encontradas[chave]["ORIGEM"]

                        primeira = ofertas_encontradas[chave]

                        codigos_duplicados.append(codigo)

                        if origem == "SQL SERVER":
                            duplicadas_sql += 1
                        else:
                            duplicadas_lote += 1

                        relatorio_duplicidades.append({
                            "RA": ra,
                            "CODIGO_OFERTA": codigo,
                            "PERIODO_LETIVO": periodo,
                            "COLUNA": coluna_sql,
                            "ARQUIVO_ATUAL": arquivo,
                            "LINHA_ATUAL": linha_excel,
                            "ORIGEM_DUPLICIDADE": origem,
                            "PRIMEIRO_ARQUIVO": primeira["ARQUIVO"],
                            "PRIMEIRA_LINHA": primeira["LINHA"]
                        })

                    else:

                        novas_ofertas[coluna_sql] = codigo

                        ofertas_encontradas[chave] = {
                            "ORIGEM": "LOTE ATUAL",
                            "ARQUIVO": arquivo,
                            "LINHA": linha_excel
                        }

                        codigos_novos.append(codigo)

                        total_ofertas_novas += 1
                        possui_oferta_nova = True

                # ==========================================
                # 9. REGISTRAR OFERTAS NOVAS
                # ==========================================

                if possui_oferta_nova:

                    novos_registros.append((
                        ra,
                        novas_ofertas["SEGUNDA"],
                        novas_ofertas["TERCA"],
                        novas_ofertas["QUARTA"],
                        novas_ofertas["QUINTA"],
                        novas_ofertas["SEXTA"],
                        novas_ofertas["PROJETO"],
                        novas_ofertas["ESTAGIO"],
                        novas_ofertas["EAD"],
                        arquivo,
                        periodo
                    ))

                    relatorio_insercoes.append({
                        "ARQUIVO": arquivo,
                        "LINHA_EXCEL": linha_excel,
                        "RA": ra,
                        "PERIODO_LETIVO": periodo,
                        "OFERTAS_NOVAS": ", ".join(
                            map(str, codigos_novos)
                        ),
                        "OFERTAS_DUPLICADAS": ", ".join(
                            map(str, codigos_duplicados)
                        )
                    })

            # ==========================================
            # 10. GERAR RELATÓRIO EXCEL
            # ==========================================

            pasta_projeto = Path(__file__).resolve().parent

            arquivo_relatorio = (
                pasta_projeto /
                f"Relatorio_Importacao_{periodo_atual}.xlsx"
            )

            df_insercoes = pd.DataFrame(relatorio_insercoes)

            df_duplicidades = pd.DataFrame(relatorio_duplicidades)

            df_resumo = pd.DataFrame([{
                "PERIODO_LETIVO": periodo_atual,
                "REGISTROS_RECEBIDOS": len(registros),
                "OFERTAS_EXISTENTES_SQL": total_existentes_sql,
                "OFERTAS_ANALISADAS": total_ofertas,
                "OFERTAS_NOVAS": total_ofertas_novas,
                "DUPLICIDADES_SQL": duplicadas_sql,
                "DUPLICIDADES_LOTE": duplicadas_lote,
                "REGISTROS_QUE_SERÃO_INSERIDOS": len(novos_registros)
            }])

            with pd.ExcelWriter(
                arquivo_relatorio,
                engine="openpyxl"
            ) as writer:

                df_resumo.to_excel(
                    writer,
                    sheet_name="RESUMO",
                    index=False
                )

                df_insercoes.to_excel(
                    writer,
                    sheet_name="INSERCOES",
                    index=False
                )

                df_duplicidades.to_excel(
                    writer,
                    sheet_name="DUPLICIDADES",
                    index=False
                )

            print("\nRelatório Excel gerado:")
            print(arquivo_relatorio)

            # ==========================================
            # 11. EXECUTAR INSERT
            # ==========================================

            if novos_registros and not simular:

                sql_insert = """
                    INSERT INTO dbo.Z_MATRICULAS_OFERTA
                    (
                        RA,
                        SEGUNDA,
                        TERCA,
                        QUARTA,
                        QUINTA,
                        SEXTA,
                        PROJETO,
                        ESTAGIO,
                        EAD,
                        NOME_PLANILHA,
                        PERIODO_LETIVO
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """

                cursor.executemany(
                    sql_insert,
                    novos_registros
                )

            # ==========================================
            # 12. COMMIT OU SIMULAÇÃO
            # ==========================================

            if simular:

                conexao.rollback()

                print("\nMODO DE SIMULAÇÃO.")
                print("Nenhum dado foi gravado.")

            else:

                conexao.commit()

                print("\nTRANSAÇÃO SQL SERVER: COMMIT")

            # ==========================================
            # 13. RESUMO FINAL
            # ==========================================

            print("\n======================================")
            print("       RESUMO DA IMPORTAÇÃO")
            print("======================================")

            print(f"Período letivo: {periodo_atual}")
            print(f"Registros recebidos: {len(registros)}")
            print(f"Ofertas existentes no SQL: {total_existentes_sql}")
            print(f"Ofertas analisadas: {total_ofertas}")
            print(f"Ofertas novas: {total_ofertas_novas}")

            print(f"Duplicidades no SQL Server: {duplicadas_sql}")
            print(f"Duplicidades entre planilhas: {duplicadas_lote}")

            print(
                f"Total de ofertas duplicadas: "
                f"{duplicadas_sql + duplicadas_lote}"
            )

            print(
                f"Registros que seriam inseridos: "
                f"{len(novos_registros)}"
            )

            print("--------------------------------------")

            if simular:
                print("MODO: SIMULAÇÃO")
                print("INSERT executado: NÃO")
                print("COMMIT executado: NÃO")

            else:
                print("MODO: IMPORTAÇÃO")
                print("INSERT executado: SIM")
                print("COMMIT executado: SIM")

            print("======================================")

            return True

        except Exception as erro:

            conexao.rollback()

            print("\nERRO DURANTE O PROCESSAMENTO")
            print(erro)
            print("TRANSAÇÃO SQL SERVER: ROLLBACK")

            return False

        finally:

            if cursor is not None:
                cursor.close()

            conexao.close()