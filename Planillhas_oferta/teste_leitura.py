import pandas as pd

from Ler_planilhas import Ler_planilhas

# Exibir todas as colunas
pd.set_option('display.max_columns', None)
pd.set_option('display.width', None)
pd.set_option('display.max_colwidth', None)

leitor = Ler_planilhas()

df = leitor.Carregar_planilhas()

if df is not None:

    print("\n=== RESUMO DA IMPORTAÇÃO ===")

    print(df.head())

    print("\nTotal de registros:", len(df))
    print("Total de colunas:", len(df.columns))

    print("\n=== NOMES DAS COLUNAS ===")

    for coluna in df.columns:
        print(coluna)