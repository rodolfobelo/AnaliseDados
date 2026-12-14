from Ler_planilhas import Ler_planilhas
from Controller_Planilha import Controller_Planilha


def main():

    print("\n=== INICIANDO IMPORTAÇÃO DE MATRÍCULAS ===\n")

    # 1. Instanciar leitor
    leitor = Ler_planilhas()

    # 2. Carregar planilhas
    df = leitor.Carregar_planilhas()

    if df is None or df.empty:
        print("Nenhum dado disponível para importação.")
        return

    print(f"\nTotal de registros preparados: {len(df)}")

    # 3. Inserir dados no SQL Server
    banco = Controller_Planilha()

    sucesso = banco.inserir_planilha(df)

    # 4. Verificar resultado da inserção
    if sucesso:

        print("\nGravação confirmada no SQL Server.")

        # 5. Mover arquivos após COMMIT
        try:

            movimentacao = leitor.Mover_planilhas_processadas()

            if movimentacao:
                print("\nImportação finalizada com sucesso!")

            else:
                print("\nDados gravados, mas os arquivos não foram movimentados.")

        except Exception as erro:

            print("\nATENÇÃO: Dados gravados no banco,")
            print("mas ocorreu um erro ao movimentar os arquivos.")
            print(f"Detalhes: {erro}")

    else:

        print("\nImportação não concluída.")
        print("As planilhas permanecerão na pasta de entrada.")


if __name__ == '__main__':
    main()