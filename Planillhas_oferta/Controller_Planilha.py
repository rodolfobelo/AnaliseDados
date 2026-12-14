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

    def inserir_planilha(self, df):

        if df is None or df.empty:
            print("Nenhum registro disponível para importação.")
            return False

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

        # Preparar registros
        registros = []

        try:

            for indice, linha in df.iterrows():

                ra = normalizar_ra(linha["RA"])

                periodo = str(linha["PERIODO_LETIVO"]).strip()

                if not periodo:
                    raise ValueError(
                        f"Período letivo ausente na linha {indice}."
                    )

                ofertas = {}

                for coluna_excel, coluna_sql in self.COLUNAS_OFERTA.items():

                    ofertas[coluna_sql] = normalizar_codigo(
                        linha[coluna_excel]
                    )

                registros.append({
                    "RA": ra,
                    "PERIODO": periodo,
                    "NOME_PLANILHA": str(linha["NOME_ARQUIVO"]).strip(),
                    "OFERTAS": ofertas
                })

        except Exception as erro:

            print(f"Erro na preparação dos dados: {erro}")
            return False

        servidor = Conexao_Banco()
        conexao = servidor.conectar()

        if conexao is None:
            return False

        cursor = None

        try:

            cursor = conexao.cursor()

            # Consultar ofertas existentes no período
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

            periodos = list({
                registro["PERIODO"]
                for registro in registros
            })

            if len(periodos) != 1:
                raise ValueError(
                    "O lote contém mais de um período letivo."
                )

            periodo_atual = periodos[0]

            cursor.execute(sql_consulta, periodo_atual)

            # Montar conjunto de ofertas já existentes
            ofertas_existentes = set()

            for linha in cursor.fetchall():

                ra_existente = str(linha[0]).strip()

                for codigo in linha[1:]:

                    if codigo is not None:

                        ofertas_existentes.add(
                            (ra_existente, int(codigo))
                        )

            print("\nConsulta de ofertas existentes concluída.")

            # Preparar somente registros com ofertas novas
            novos_registros = []

            total_ofertas = 0
            ofertas_duplicadas = 0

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

                    else:

                        novas_ofertas[coluna_sql] = codigo

                        ofertas_existentes.add(chave)

                        possui_oferta_nova = True

                # Inserir somente se existir oferta nova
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

            # Executar INSERT somente se houver registros novos
            if novos_registros:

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

                cursor.fast_executemany = True

                cursor.executemany(
                    sql_insert,
                    novos_registros
                )

            # Confirmar transação
            conexao.commit()

            print("\n======================================")
            print("       RESUMO DA IMPORTAÇÃO")
            print("======================================")

            print(f"Registros recebidos: {len(registros)}")
            print(f"Ofertas analisadas: {total_ofertas}")
            print(f"Ofertas duplicadas: {ofertas_duplicadas}")
            print(f"Registros inseridos: {len(novos_registros)}")

            print("--------------------------------------")
            print("TRANSAÇÃO SQL SERVER: COMMIT")
            print("======================================")

            return True

        except Exception as erro:

            conexao.rollback()

            print("\nERRO DURANTE A IMPORTAÇÃO")
            print(f"Detalhes: {erro}")
            print("TRANSAÇÃO SQL SERVER: ROLLBACK")

            return False

        finally:

            if cursor is not None:
                cursor.close()

            conexao.close()