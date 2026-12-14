from pathlib import Path
import zipfile

pasta = Path(__file__).resolve().parent / "Matriculas_Entrada"

print("\n=== DIAGNÓSTICO DAS PLANILHAS ===\n")

for arquivo in sorted(pasta.glob("*.xlsx")):

    if arquivo.name.startswith("~$"):
        continue

    valido = zipfile.is_zipfile(arquivo)

    with open(arquivo, "rb") as f:
        assinatura = f.read(8).hex(" ").upper()

    if valido:
        status = "OK - FORMATO XLSX"
    else:
        status = "ERRO - FORMATO INVÁLIDO OU DIFERENTE"

    print(f"Arquivo: {arquivo.name}")
    print(f"Tamanho: {arquivo.stat().st_size} bytes")
    print(f"Assinatura: {assinatura}")
    print(f"Resultado: {status}")
    print("-" * 70)