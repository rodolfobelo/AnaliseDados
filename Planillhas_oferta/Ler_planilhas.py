
from pathlib import Path
import pandas as pd
import shutil


class Ler_planilhas:

    def __init__(self):

        self.pasta_entrada = (
            Path(__file__).resolve().parent / "Matriculas_Entrada"
        )

        self.pasta_processadas = (
            Path(__file__).resolve().parent / "Matriculas_Processadas"
        )

        self.periodo_letivo = "20271"

        self.arquivos_carregados = []

    def Carregar_planilhas(self):

        # Criar pastas, caso ainda não existam
        self.pasta_entrada.mkdir(parents=True, exist_ok=True)
        self.pasta_processadas.mkdir(parents=True, exist_ok=True)

        # Localizar arquivos Excel
        arquivos = sorted(
            arquivo
            for arquivo in self.pasta_entrada.glob("*.xlsx")
            if not arquivo.name.startswith("~$")
        )

        if not arquivos:
            print("Nenhuma planilha encontrada na pasta de entrada.")
            return None

        lista_planilhas = []
        erros = []

        self.arquivos_carregados = []

        # Processar cada planilha
        for arquivo in arquivos:

            try:

                print(f"Lendo planilha: {arquivo.name}")

                df = pd.read_excel(
                    arquivo,
                    engine="openpyxl",
                    dtype={"RA": str}
                )

                if df.empty:
                    raise ValueError("Planilha sem registros.")

                # Identificação do arquivo
                df["NOME_ARQUIVO"] = arquivo.name

                # Identificação da linha original no Excel
                df["LINHA_EXCEL"] = range(2, len(df) + 2)

                # Período letivo
                df["PERIODO_LETIVO"] = self.periodo_letivo

                # Adicionar à lista
                lista_planilhas.append(df)

                self.arquivos_carregados.append(arquivo)

                print(
                    f"Planilha carregada: {arquivo.name} "
                    f"| Registros: {len(df)}"
                )

            except Exception as erro:

                erros.append(
                    f"{arquivo.name}: {erro}"
                )

        # Se algum arquivo apresentar erro, interromper o lote
        if erros:

            self.arquivos_carregados = []

            print("\nErros encontrados durante a leitura:")

            for erro in erros:
                print(erro)

            raise RuntimeError(
                "Processamento interrompido. "
                "Nenhum arquivo foi movido."
            )

        # Consolidar todas as planilhas
        planilha_unica = pd.concat(
            lista_planilhas,
            ignore_index=True
        )

        print("\nConsolidação concluída!")
        print(f"Total de planilhas: {len(lista_planilhas)}")
        print(f"Total de registros: {len(planilha_unica)}")

        return planilha_unica

    def Mover_planilhas_processadas(self):

        if not self.arquivos_carregados:
            print("Nenhum arquivo para movimentar.")
            return False

        # Evitar sobrescrever arquivos já existentes
        for arquivo in self.arquivos_carregados:

            destino = self.pasta_processadas / arquivo.name

            if destino.exists():
                raise FileExistsError(
                    f"O arquivo já existe na pasta processada: "
                    f"{arquivo.name}"
                )

        # Movimentar arquivos após confirmação da gravação no banco
        for arquivo in self.arquivos_carregados:

            destino = self.pasta_processadas / arquivo.name

            shutil.move(
                str(arquivo),
                str(destino)
            )

            print(f"Arquivo movimentado: {arquivo.name}")

        self.arquivos_carregados = []

        print("\nMovimentação concluída com sucesso!")

        return True
