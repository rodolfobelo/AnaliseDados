
import csv

arquivo_origem = "rodolfo.txt"
arquivo_destino = "rodolfo_corrigido.txt"

total_registros = 0
linhas_corrigidas = 0

with open(
    arquivo_origem,
    "r",
    encoding="utf-8-sig",
    newline=""
) as origem, open(
    arquivo_destino,
    "w",
    encoding="utf-8",
    newline=""
) as destino:

    leitor = csv.reader(origem, delimiter=";")
    escritor = csv.writer(
        destino,
        delimiter=";",
        quotechar='"',
        quoting=csv.QUOTE_MINIMAL,
        lineterminator="\r\n"
    )

    cabecalho = next(leitor)

    if len(cabecalho) != 18:
        raise ValueError("Cabeçalho diferente de 18 colunas.")

    escritor.writerow(cabecalho)

    for numero_linha, linha in enumerate(leitor, start=2):

        total_registros += 1

        if len(linha) == 19:
            # Reúne os dois fragmentos de EMAIL.
            # Mantém as demais colunas nas posições originais.
            linha = (
                linha[:14]
                + [linha[14] + ";" + linha[15]]
                + linha[16:]
            )
            linhas_corrigidas += 1

        if len(linha) != 18:
            raise ValueError(
                f"Linha {numero_linha} possui "
                f"{len(linha)} campos."
            )

        escritor.writerow(linha)

if total_registros != 271661:
    raise ValueError(
        f"Quantidade inesperada: {total_registros}"
    )

if linhas_corrigidas != 11:
    raise ValueError(
        f"Quantidade de linhas corrigidas inesperada: "
        f"{linhas_corrigidas}"
    )

print("Arquivo preparado com sucesso.")
print("Registros:", total_registros)
print("Linhas corrigidas:", linhas_corrigidas)
print("Arquivo:", arquivo_destino)