
from Conexao import Conexao_Banco

banco = Conexao_Banco()
conexao = banco.conectar()

if conexao:

    cursor = conexao.cursor()

    cursor.execute("""
        SELECT
            @@SERVERNAME AS SERVIDOR,
            DB_NAME() AS BANCO,
            SUSER_SNAME() AS USUARIO
    """)

    resultado = cursor.fetchone()

    print("\n=== TESTE DE CONEXÃO ===")
    print(f"Servidor: {resultado.SERVIDOR}")
    print(f"Banco: {resultado.BANCO}")
    print(f"Usuário: {resultado.USUARIO}")

    cursor.close()
    conexao.close()

    print("\nConexão encerrada com sucesso!")
