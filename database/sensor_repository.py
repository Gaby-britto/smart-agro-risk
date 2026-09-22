import sqlite3
import sys
from pathlib import Path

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

def save_sensor_record(readings: dict) -> None:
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
