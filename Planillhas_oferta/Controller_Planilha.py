from Conexao import Conexao_Banco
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

    def inserir_planilha(self, df, simular=True):

        if df is None or df.empty:
            print("Nenhum registro disponível para importação.")
            return False

        # ==========================================
        # 1. VALIDAR ESTRUTURA DO DATAFRAME
        # ==========================================

        colunas_obrigatorias = [
            "RA",
            *self.COLUNAS_OFERTA.keys(),
            "NOME_ARQUIVO",
            "PERIODO_LETIVO"
        ]

        faltantes = [
            coluna for coluna in colunas_obrigatorias
            if coluna not in df.columns
        ]

        if faltantes:
            print(f"Colunas ausentes: {faltantes}")
            return False

        extras = [
            coluna for coluna in df.columns
            if coluna not in colunas_obrigatorias
        ]

        if extras:
            print(f"Colunas não esperadas: {extras}")
            return False

        # ==========================================
        # 2. FUNÇÕES DE NORMALIZAÇÃO
        # ==========================================

        def normalizar_ra(valor):

            if pd.isna(valor) or str(valor).strip() == "":
                raise ValueError("Registro encontrado sem RA.")

            return str(valor).strip()

        def normalizar_codigo(valor):

            if pd.isna(valor) or str(valor).strip() == "":
                return None

            try:
                numero = Decimal(str(valor).strip())

                if not numero.is_finite():
                    raise ValueError("Código não é um número válido.")

                if numero != numero.to_integral_value():
                    raise ValueError("Código precisa ser inteiro.")

                return int(numero)

            except (InvalidOperation, ValueError):
                raise ValueError(
                    f"Código de oferta inválido: {valor}"
                )

        # ==========================================
        # 3. PREPARAR REGISTROS
        # ==========================================

        registros = []

        try:

            for indice, linha in df.iterrows():

                ra = normalizar_ra(linha["RA"])

                valor_periodo = linha["PERIODO_LETIVO"]

                if (
                    pd.isna(valor_periodo)
                    or str(valor_periodo).strip() == ""
                ):
                    raise ValueError(
                        f"Período letivo ausente na linha {indice}."
                    )

                periodo = str(valor_periodo).strip()

                valor_arquivo = linha["NOME_ARQUIVO"]

                if (
                    pd.isna(valor_arquivo)
                    or str(valor_arquivo).strip() == ""
                ):
                    raise ValueError(
                        f"Nome do arquivo ausente na linha {indice}."
                    )

                ofertas = {}

                for coluna_excel, coluna_sql in self.COLUNAS_OFERTA.items():

                    valor = linha[coluna_excel]
                
                    try:
                
                        ofertas[coluna_sql] = normalizar_codigo(valor)
                
                    except ValueError as erro:
                
                        # Identificar a linha original no Excel
                        linha_excel = indice + 2
                
                        raise ValueError(
                            f"\nDADO FORA DO PADRÃO!"
                            f"\nArquivo: {linha['NOME_ARQUIVO']}"
                            f"\nLinha do Excel: {linha_excel}"
                            f"\nRA: {ra}"
                            f"\nColuna: {coluna_excel}"
                            f"\nCampo SQL: {coluna_sql}"
                            f"\nValor encontrado: {valor}"
                            f"\nMotivo: {erro}"
                        )

                registros.append({
                    "RA": ra,
                    "PERIODO": periodo,
                    "NOME_PLANILHA": str(valor_arquivo).strip(),
                    "OFERTAS": ofertas
                })

        except Exception as erro:

            print(f"\nErro na preparação dos dados: {erro}")
            return False

        # ==========================================
        # 4. VALIDAR PERÍODO DO LOTE
        # ==========================================

        periodos = list({
            registro["PERIODO"]
            for registro in registros
        })

        if len(periodos) != 1:
            print("\nERRO: O lote contém mais de um período letivo.")
            return False

        periodo_atual = periodos[0]

        print(f"\nPeríodo letivo: {periodo_atual}")

        # ==========================================
        # 5. CONECTAR AO SQL SERVER
        # ==========================================

        servidor = Conexao_Banco()
        conexao = servidor.conectar()

        if conexao is None:
            print("\nNão foi possível conectar ao SQL Server.")
            return False

        cursor = None

        try:

            cursor = conexao.cursor()

            # ==========================================
            # 6. CONSULTAR OFERTAS EXISTENTES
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
                    EAD
                FROM dbo.Z_MATRICULAS_OFERTA
                WHERE PERIODO_LETIVO = ?
            """

            cursor.execute(sql_consulta, periodo_atual)

            ofertas_existentes = set()

            for linha in cursor.fetchall():

                ra_existente = str(linha[0]).strip()

                for codigo in linha[1:]:

                    if codigo is not None:

                        ofertas_existentes.add(
                            (ra_existente, int(codigo))
                        )

            print("\nConsulta de ofertas existentes concluída.")

            # ==========================================
            # 7. IDENTIFICAR DUPLICIDADES
            # ==========================================

            novos_registros = []

            total_ofertas = 0
            ofertas_duplicadas = 0
            exemplos_duplicidades = []

            for registro in registros:

                ra = registro["RA"]
                ofertas = registro["OFERTAS"]

                novas_ofertas = {}
                possui_oferta_nova = False

                for coluna_sql, codigo in ofertas.items():

                    if codigo is None:
                        novas_ofertas[coluna_sql] = None
                        continue

                    total_ofertas += 1

                    chave = (ra, codigo)

                    if chave in ofertas_existentes:

                        novas_ofertas[coluna_sql] = None

                        ofertas_duplicadas += 1

                        if len(exemplos_duplicidades) < 20:

                            exemplos_duplicidades.append(
                                {
                                    "RA": ra,
                                    "OFERTA": codigo,
                                    "COLUNA": coluna_sql,
                                    "ARQUIVO": registro["NOME_PLANILHA"]
                                }
                            )

                    else:

                        novas_ofertas[coluna_sql] = codigo

                        # Evita duplicidade também entre planilhas
                        # e dentro do próprio lote.
                        ofertas_existentes.add(chave)

                        possui_oferta_nova = True

                # Somente incluir registros que possuam
                # pelo menos uma oferta nova.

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
                        registro["NOME_PLANILHA"],
                        registro["PERIODO"]

                    ))

            # ==========================================
            # 8. EXIBIR EXEMPLOS DE DUPLICIDADES
            # ==========================================

            if exemplos_duplicidades:

                print("\nEXEMPLOS DE OFERTAS DUPLICADAS")
                print("--------------------------------------")

                for exemplo in exemplos_duplicidades:

                    print(
                        f"RA: {exemplo['RA']} | "
                        f"Oferta: {exemplo['OFERTA']} | "
                        f"Coluna: {exemplo['COLUNA']} | "
                        f"Arquivo: {exemplo['ARQUIVO']}"
                    )

                if ofertas_duplicadas > 20:
                    print(
                        f"... e outras "
                        f"{ofertas_duplicadas - 20} duplicidades."
                    )

            # ==========================================
            # 9. INSERIR REGISTROS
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
            # 10. CONFIRMAR OU SIMULAR
            # ==========================================

            if simular:

                # Desfaz qualquer transação aberta.
                # Nenhum INSERT foi executado.
                conexao.rollback()

                print("\nMODO DE SIMULAÇÃO: nenhum dado foi gravado.")

            else:

                conexao.commit()

                print("\nTRANSAÇÃO SQL SERVER: COMMIT")

            # ==========================================
            # 11. RELATÓRIO FINAL
            # ==========================================

            print("\n======================================")
            print("       RESUMO DA IMPORTAÇÃO")
            print("======================================")

            print(f"Registros recebidos: {len(registros)}")
            print(f"Ofertas analisadas: {total_ofertas}")
            print(f"Ofertas duplicadas: {ofertas_duplicadas}")
            print(f"Registros que seriam inseridos: {len(novos_registros)}")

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
            print(f"Detalhes: {erro}")
            print("TRANSAÇÃO SQL SERVER: ROLLBACK")

            return False

        finally:

            if cursor is not None:
                cursor.close()

            conexao.close()