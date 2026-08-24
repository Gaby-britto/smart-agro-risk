from src.database_setup import get_connection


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
    """

    missing_fields = [
        field
        for field in PERSISTED_FIELDS
        if field not in readings
    ]

    if missing_fields:
        raise ValueError(
            "Snapshot incompleto para persistência. "
            "Campos ausentes: "
            + ", ".join(missing_fields)
        )

    return {
        field: readings[field]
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

    except Exception as error:

        connection.rollback()

        print(
            f"\n❌ Erro ao salvar registro: {error}"
        )

        raise

    finally:

        connection.close()