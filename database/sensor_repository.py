import sqlite3
import sys
from pathlib import Path

import pandas as pd

# database/ fica fora de src/, mas os módulos abaixo (assim como o
# restante da aplicação) são resolvidos como módulos de topo de
# src/ - ver tests/_pathsetup.py e o comentário em main.py sobre a
# forma como o sys.path é montado. Garantimos aqui que src/ esteja
# no sys.path mesmo quando este módulo é importado isoladamente
# (por exemplo, em testes), evitando que exceptions.py/validation.py
# sejam carregados duas vezes sob nomes de módulo diferentes
# ("exceptions" vs "src.exceptions"), o que quebraria comparações
# de tipo (isinstance) entre as duas cópias da mesma exceção.
_SRC_DIRECTORY = Path(__file__).resolve().parent.parent / "src"

if str(_SRC_DIRECTORY) not in sys.path:
    sys.path.insert(0, str(_SRC_DIRECTORY))

from database_setup import get_connection
from exceptions import DatabaseError, DataValidationError
from validation import validate_sensor_reading
from config import (
    DEFAULT_EQUIPMENT_ID,
    DEFAULT_OPERATION_TYPE,
    DEFAULT_REGION,
)


# ==========================================================
# Campos persistidos no banco
# ==========================================================

PERSISTED_FIELDS = [
    "soil_moisture",
    "pitch",
    "roll",
    "water_distance",
    "precipitation_mm",
    "soil_risk",
    "pitch_risk",
    "roll_risk",
    "water_risk",
    "precipitation_risk",
    "sensor_operational_risk",
    "operational_risk",
    "predicted_risk",
    "predictive_risk_score"
]


# ==========================================================
# Preparação dos dados
# ==========================================================

def prepare_sensor_record(readings: dict) -> dict:
    """
    Prepara e valida o snapshot operacional
    antes da persistência.

    Além de checar a presença de todos os campos obrigatórios,
    valida os valores numéricos (intervalo fisicamente plausível)
    e os campos de risco (enum LOW/MEDIUM/HIGH/CRITICAL),
    impedindo que dados inconsistentes cheguem ao banco de dados.
    """

    missing_fields = [
        field
        for field in PERSISTED_FIELDS
        if field not in readings
    ]

    if missing_fields:
        raise DataValidationError(
            "Snapshot incompleto para persistência. "
            "Campos ausentes: "
            + ", ".join(missing_fields)
        )

    sanitized_readings = validate_sensor_reading(readings)

    return {
        field: sanitized_readings[field]
        for field in PERSISTED_FIELDS
    }


# ==========================================================
# Persistência
# ==========================================================

def save_sensor_record(
    readings: dict,
    *,
    region: str = None,
    equipment_id: str = None,
    operation_type: str = None,
) -> None:
    """
    Persiste o snapshot operacional completo
    na tabela sensor_readings.

    ``region``, ``equipment_id`` e ``operation_type`` identificam o
    contexto operacional da leitura (ver menu.py - opção de
    selecionar o contexto atual) e alimentam a segmentação por
    equipamento/região/operação exibida no dashboard. Quando não
    informados, assumem o valor padrão configurado em
    ``src/config.py`` (sobrescrevível via ``.env``), para que uma
    leitura nunca deixe de ser salva por falta desse contexto.
    """

    # Levanta DataValidationError caso os dados estejam
    # incompletos ou inconsistentes, antes de qualquer
    # tentativa de acesso ao banco.
    record = prepare_sensor_record(readings)

    region = region or DEFAULT_REGION
    equipment_id = equipment_id or DEFAULT_EQUIPMENT_ID
    operation_type = operation_type or DEFAULT_OPERATION_TYPE

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO sensor_readings (
                soil_moisture,
                pitch,
                roll,
                water_distance,
                precipitation_mm,

                soil_risk,
                pitch_risk,
                roll_risk,
                water_risk,
                precipitation_risk,

                sensor_operational_risk,
                operational_risk,

                predicted_risk,
                predictive_risk_score,

                region,
                equipment_id,
                operation_type
            )
            VALUES (?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?,
                    ?, ?,
                    ?, ?,
                    ?, ?, ?)
        """, (
            record["soil_moisture"],
            record["pitch"],
            record["roll"],
            record["water_distance"],
            record["precipitation_mm"],

            record["soil_risk"],
            record["pitch_risk"],
            record["roll_risk"],
            record["water_risk"],
            record["precipitation_risk"],

            record["sensor_operational_risk"],
            record["operational_risk"],

            record["predicted_risk"],
            record["predictive_risk_score"],

            region,
            equipment_id,
            operation_type
        ))

        connection.commit()

        print(
            "\n✅ Registro salvo no banco com sucesso!"
        )

    except sqlite3.Error as error:

        connection.rollback()

        raise DatabaseError(
            f"Erro ao salvar registro no banco de dados: {error}"
        ) from error

    finally:

        connection.close()


# ==========================================================
# Leitura do histórico real (dashboard)
# ==========================================================

def fetch_sensor_history(limit: int = None) -> pd.DataFrame:
    """
    Retorna, como um DataFrame do pandas, o histórico real de
    leituras persistidas na tabela sensor_readings - a fonte de
    dados usada pelo dashboard para os filtros de segmentação, a
    tendência de risco e os alertas/recomendações (em vez do
    dataset de treinamento, que é usado apenas para as métricas e
    gráficos de análise do modelo).

    Retorna um DataFrame vazio (com as colunas esperadas, mas sem
    linhas) em vez de levantar uma exceção quando a tabela ainda
    não possui nenhum registro - por exemplo, antes da primeira
    leitura feita pela opção '1' do menu.

    ``limit``, se informado, restringe a consulta às ``limit``
    leituras mais recentes.
    """

    connection = get_connection()

    try:
        query = "SELECT * FROM sensor_readings ORDER BY created_at DESC"

        if limit is not None:
            query += f" LIMIT {int(limit)}"

        history_dataframe = pd.read_sql_query(
            query,
            connection,
            parse_dates=["created_at"],
        )

    except (sqlite3.Error, pd.errors.DatabaseError) as error:

        raise DatabaseError(
            f"Erro ao consultar o histórico de leituras: {error}"
        ) from error

    finally:

        connection.close()

    # Registros persistidos antes da Sprint 4 não possuem contexto
    # operacional (colunas adicionadas por migração - ver
    # database_setup.py); exibidos como "Não informado" em vez de
    # None/NaN, para não quebrar os filtros e gráficos do dashboard.
    for context_column in ("region", "equipment_id", "operation_type"):
        if context_column in history_dataframe.columns:
            history_dataframe[context_column] = history_dataframe[
                context_column
            ].fillna("Não informado")

    return history_dataframe.sort_values(
        "created_at", ascending=True
    ).reset_index(drop=True)
    """
    Persiste o snapshot operacional completo
    na tabela sensor_readings.
    """

    # Levanta DataValidationError caso os dados estejam
    # incompletos ou inconsistentes, antes de qualquer
    # tentativa de acesso ao banco.
    record = prepare_sensor_record(readings)

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO sensor_readings (
                soil_moisture,
                pitch,
                roll,
                water_distance,
                precipitation_mm,

                soil_risk,
                pitch_risk,
                roll_risk,
                water_risk,
                precipitation_risk,

                sensor_operational_risk,
                operational_risk,

                predicted_risk,
                predictive_risk_score
            )
            VALUES (?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?,
                    ?, ?,
                    ?, ?)
        """, (
            record["soil_moisture"],
            record["pitch"],
            record["roll"],
            record["water_distance"],
            record["precipitation_mm"],

            record["soil_risk"],
            record["pitch_risk"],
            record["roll_risk"],
            record["water_risk"],
            record["precipitation_risk"],

            record["sensor_operational_risk"],
            record["operational_risk"],

            record["predicted_risk"],
            record["predictive_risk_score"]
        ))

        connection.commit()

        print(
            "\n✅ Registro salvo no banco com sucesso!"
        )

    except sqlite3.Error as error:

        connection.rollback()

        raise DatabaseError(
            f"Erro ao salvar registro no banco de dados: {error}"
        ) from error

    finally:

        connection.close()
