from Conexao import Conexao_Banco
import pandas as pd
from decimal import Decimal, InvalidOperation


class Controller_Planilha:

    def inserir_planilha(self, df):

        # Validar DataFrame
        if df is None or df.empty:
            print("Nenhum registro disponível para importação.")
            return False

        # Colunas esperadas
        colunas_obrigatorias = [
            "RA",
            "SEGUNDA-FEIRA - CÓDIGO",
            "TERÇA-FEIRA - CÓDIGO",
            "QUARTA-FEIRA - CÓDIGO",
            "QUINTA-FEIRA - CÓDIGO",
            "SEXTA-FEIRA - CÓDIGO",
            "PROJETO - CÓDIGO",
            "CÓDIGO ESTÁGIO",
            "EAD - CÓDIGO",
            "NOME_ARQUIVO",
            "PERIODO_LETIVO"
        ]

        # Validar estrutura
        colunas_faltantes = [
            coluna for coluna in colunas_obrigatorias
            if coluna not in df.columns
        ]

        if colunas_faltantes:
            print(f"Colunas ausentes: {colunas_faltantes}")
            return False

        # Validar colunas adicionais
        colunas_extras = [
            coluna for coluna in df.columns
            if coluna not in colunas_obrigatorias
        ]

        if colunas_extras:
            print(f"Colunas não esperadas: {colunas_extras}")
            return False

        # Preparar valores numéricos
        def converter_inteiro(valor, coluna, indice):

            if pd.isna(valor) or str(valor).strip() == "":
                return None

            try:
                numero = Decimal(str(valor).strip())

                if numero != numero.to_integral_value():
                    raise ValueError("Valor não é um número inteiro.")

                return int(numero)

            except (InvalidOperation, ValueError):
                raise ValueError(
                    f"Valor inválido na coluna {coluna}, "
                    f"registro {indice}: {valor}"
                )

        # Preparar registros
        registros = []

        try:

            for indice, linha in df.iterrows():

                registros.append((

                    str(linha["RA"]).strip()
                    if pd.notna(linha["RA"]) else None,

                    converter_inteiro(
                        linha["SEGUNDA-FEIRA - CÓDIGO"],
                        "SEGUNDA-FEIRA",
                        indice
                    ),

                    converter_inteiro(
                        linha["TERÇA-FEIRA - CÓDIGO"],
                        "TERÇA-FEIRA",
                        indice
                    ),

                    converter_inteiro(
                        linha["QUARTA-FEIRA - CÓDIGO"],
                        "QUARTA-FEIRA",
                        indice
                    ),

                    converter_inteiro(
                        linha["QUINTA-FEIRA - CÓDIGO"],
                        "QUINTA-FEIRA",
                        indice
                    ),

                    converter_inteiro(
                        linha["SEXTA-FEIRA - CÓDIGO"],
                        "SEXTA-FEIRA",
                        indice
                    ),

                    converter_inteiro(
                        linha["PROJETO - CÓDIGO"],
                        "PROJETO",
                        indice
                    ),

                    converter_inteiro(
                        linha["CÓDIGO ESTÁGIO"],
                        "ESTÁGIO",
                        indice
                    ),

                    converter_inteiro(
                        linha["EAD - CÓDIGO"],
                        "EAD",
                        indice
                    ),

                    str(linha["NOME_ARQUIVO"]).strip(),

                    str(linha["PERIODO_LETIVO"]).strip()

                ))

        except Exception as erro:

            print(f"Erro na preparação dos registros: {erro}")
            return False

        # SQL INSERT
        sql = """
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

        banco = Conexao_Banco()
        conexao = banco.conectar()

        if conexao is None:
            print("Não foi possível conectar ao SQL Server.")
            return False

        cursor = None

        try:

            cursor = conexao.cursor()

            cursor.executemany(sql, registros)

            conexao.commit()

            print("\nImportação concluída com sucesso!")
            print(f"Total de registros inseridos: {len(registros)}")

            return True

        except Exception as erro:

            conexao.rollback()

            print("\nErro durante a inserção dos dados.")
            print(f"Detalhes: {erro}")
            print("Transação desfeita (ROLLBACK).")

            return False

        finally:

            if cursor is not None:
                cursor.close()

            conexao.close()