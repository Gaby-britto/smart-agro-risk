import sqlite3
from pathlib import Path


# ==========================================================
# AgroGuardian AI - Database Setup
# Challenge Sompo Seguros
# Sprint 3 - Integração
# ==========================================================

# ==========================================================
# Caminhos do projeto
# ==========================================================

# src/database_setup.py
# parent      → src/
# parent.parent → raiz do projeto
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Pasta do banco
DATABASE_DIRECTORY = PROJECT_ROOT / "database"

# Cria a pasta caso não exista
DATABASE_DIRECTORY.mkdir(
    parents=True,
    exist_ok=True
)

# Caminho do banco
DATABASE_PATH = DATABASE_DIRECTORY / "agroguardian.db"


# ==========================================================
# Conexão com banco
# ==========================================================

def get_connection():
    """
    Cria e retorna uma conexão com o banco SQLite.
    """
    return sqlite3.connect(DATABASE_PATH)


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

    except Exception as error:

        conn.rollback()

        print(
            f"\n❌ Erro ao configurar o banco: {error}"
        )

        raise

    finally:
        conn.close()


# ==========================================================
# Execução
# ==========================================================

if __name__ == "__main__":

    create_tables()

    print(
        "\n Setup do banco finalizado com sucesso!"
    )