import os
import sqlite3
import stat

from config import DATABASE_PATH
from exceptions import DatabaseError


# ==========================================================
# AgroGuardian AI - Database Setup
# Challenge Sompo Seguros
# Sprint 4 - Consolidação do MVP
# ==========================================================

# ==========================================================
# Caminhos do banco
# ==========================================================

# O caminho do banco é resolvido por src/config.py a partir da
# variável de ambiente AGROGUARDIAN_DB_PATH (ver .env.example),
# com o mesmo valor padrão utilizado nas Sprints anteriores.
DATABASE_DIRECTORY = DATABASE_PATH.parent

# Cria a pasta caso não exista.
DATABASE_DIRECTORY.mkdir(
    parents=True,
    exist_ok=True
)


# ==========================================================
# Controle de acesso ao arquivo do banco
# ==========================================================

def _restrict_database_file_permissions() -> None:
    """
    Restringe a permissão do arquivo SQLite para leitura e
    escrita apenas pelo usuário dono do processo.

    Essa medida reduz o risco de outros usuários do mesmo sistema
    lerem ou alterarem os dados operacionais persistidos. Não tem
    efeito em sistemas de arquivos que não suportam permissões
    POSIX (por exemplo, algumas configurações de Windows), caso em
    que o ajuste é simplesmente ignorado.
    """

    if not DATABASE_PATH.exists():
        return

    try:
        os.chmod(
            DATABASE_PATH,
            stat.S_IRUSR | stat.S_IWUSR
        )

    except (OSError, NotImplementedError):
        # Sistema de arquivos sem suporte a permissões POSIX.
        pass


# ==========================================================
# Conexão com banco
# ==========================================================

def get_connection() -> sqlite3.Connection:
    """
    Cria e retorna uma conexão com o banco SQLite.

    Além de abrir a conexão, habilita a verificação de chaves
    estrangeiras (desativada por padrão no SQLite) para reforçar a
    integridade referencial do banco.
    """

    try:
        connection = sqlite3.connect(DATABASE_PATH)
        connection.execute("PRAGMA foreign_keys = ON")

        return connection

    except sqlite3.Error as error:

        raise DatabaseError(
            "Não foi possível conectar ao banco de dados "
            f"({DATABASE_PATH}): {error}"
        ) from error


# ==========================================================
# Criação das tabelas
# ==========================================================

def create_tables():
    """
    Cria as tabelas necessárias para o projeto.
    """

    conn = get_connection()

    try:
        cursor = conn.cursor()

        # --------------------------------------------------
        # Tabela da Sprint 2
        # --------------------------------------------------

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sensors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                umidade REAL,
                inclinacao REAL,
                distancia_agua REAL,
                chuva REAL,
                solo TEXT,
                operacao TEXT,
                historico INTEGER,
                risco TEXT,
                data_registro TIMESTAMP
            )
        """)

        # --------------------------------------------------
        # Tabela da Sprint 3
        # --------------------------------------------------

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sensor_readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                soil_moisture REAL NOT NULL,
                pitch REAL NOT NULL,
                roll REAL NOT NULL,
                water_distance REAL NOT NULL,
                precipitation_mm REAL NOT NULL,

                soil_risk TEXT NOT NULL,
                pitch_risk TEXT NOT NULL,
                roll_risk TEXT NOT NULL,
                water_risk TEXT NOT NULL,
                precipitation_risk TEXT NOT NULL,

                sensor_operational_risk TEXT NOT NULL,
                operational_risk TEXT NOT NULL,

                predicted_risk TEXT NOT NULL,
                predictive_risk_score REAL NOT NULL,

                created_at TIMESTAMP
                    DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.commit()

        print("\n Banco conectado com sucesso!")
        print(" Tabelas verificadas/criadas com sucesso!")
        print(f" Banco: {DATABASE_PATH}")

    except sqlite3.Error as error:

        conn.rollback()

        raise DatabaseError(
            f"Erro ao configurar o banco: {error}"
        ) from error

    finally:
        conn.close()

    # A permissão só pode ser ajustada depois que o arquivo do
    # banco efetivamente existe no disco.
    _restrict_database_file_permissions()


# ==========================================================
# Execução
# ==========================================================

if __name__ == "__main__":

    try:
        create_tables()

        print(
            "\n Setup do banco finalizado com sucesso!"
        )

    except DatabaseError as error:

        print(
            f"\n❌ {error}"
        )
