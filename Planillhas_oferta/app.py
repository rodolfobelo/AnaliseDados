from Ler_planilhas import Ler_planilhas
from Controller_Planilha import Controller_Planilha


def main():

    # ==========================================
    # CONFIGURAÇÃO DE EXECUÇÃO
    # ==========================================

    SIMULAR = False

    print("\n======================================")
    print("   IMPORTAÇÃO DE MATRÍCULAS")
    print("======================================")

    if SIMULAR:
        print("MODO DE EXECUÇÃO: SIMULAÇÃO")
    else:
        print("MODO DE EXECUÇÃO: PRODUÇÃO")

    # ==========================================
    # 1. CARREGAR PLANILHAS
    # ==========================================

    leitor = Ler_planilhas()

    try:

        df = leitor.Carregar_planilhas()

    except Exception as erro:

        print("\nErro ao carregar as planilhas.")
        print(f"Detalhes: {erro}")
        return

    if df is None or df.empty:

        print("\nNenhum dado disponível para processamento.")
        return

    print(f"\nTotal de registros preparados: {len(df)}")

    # ==========================================
    # 2. PROCESSAR DADOS
    # ==========================================

    banco = Controller_Planilha()

    sucesso = banco.inserir_planilha(
        df,
        simular=SIMULAR
    )

    if not sucesso:

        print("\nProcessamento não concluído.")
        print("As planilhas permanecerão na pasta de entrada.")

        return

    # ==========================================
    # 3. TRATAR RESULTADO DA SIMULAÇÃO
    # ==========================================

    if SIMULAR:

        print("\n======================================")
        print("       SIMULAÇÃO CONCLUÍDA")
        print("======================================")

        print("Nenhum dado foi gravado no SQL Server.")
        print("Nenhum arquivo foi movimentado.")

        return

    # ==========================================
    # 4. MOVIMENTAR ARQUIVOS APÓS COMMIT
    # ==========================================

    print("\nGravação confirmada no SQL Server.")

    try:

        movimentacao = leitor.Mover_planilhas_processadas()

        if movimentacao:

            print("\nImportação finalizada com sucesso!")

        else:

            print(
                "\nDados gravados, mas os arquivos "
                "não foram movimentados."
            )

    except Exception as erro:

        print("\nATENÇÃO: Dados gravados no banco,")
        print("mas ocorreu um erro ao movimentar os arquivos.")

        print(f"Detalhes: {erro}")


if __name__ == "__main__":
    main()