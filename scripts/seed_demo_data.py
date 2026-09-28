# ==========================================================
# AgroGuardian AI - Seed de dados de demonstração
# ==========================================================

"""
Popula a tabela sensor_readings com leituras de demonstração, sem
precisar da simulação do ESP32 no Wokwi.

Por que isso é legítimo para esta entrega: o enunciado do Challenge
permite expressamente "o uso de dados simulados e exemplos
fictícios para ilustrar a proposta". Este script gera valores de
sensores plausíveis e os envia pelo MESMO caminho que uma leitura
real percorreria:

- risco por sensor calculado com as mesmas regras determinísticas
  usadas no firmware/dashboard (calculate_sensor_risk);
- risco de precipitação e risco operacional calculados com
  src/risk/risk_service.py (o mesmo módulo usado pela aplicação);
- previsão gerada pelo MODELO TREINADO de verdade
  (ml.prediction_service.get_prediction) - não é um valor chutado;
- persistido com database.sensor_repository.save_sensor_record,
  a mesma função usada pelo menu.

A única etapa "pulada" é a simulação do hardware em si (ESP32 /
Wokwi). Os registros ficam espalhados pelos últimos `--days` dias,
para que o gráfico de tendência do dashboard tenha o que mostrar.

Uso:
    python scripts/seed_demo_data.py
    python scripts/seed_demo_data.py --n 80 --days 21
    python scripts/seed_demo_data.py --reset   # apaga tudo antes de gerar
"""

from __future__ import annotations

import argparse
import random
import sys
import warnings
from datetime import datetime, timedelta
from pathlib import Path

warnings.filterwarnings("ignore", category=UserWarning, module="sklearn")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIRECTORY = PROJECT_ROOT / "src"

for path in (str(SRC_DIRECTORY), str(PROJECT_ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)

from config import (  # noqa: E402
    EQUIPMENT_IDS,
    OPERATION_TYPES,
    OPERATIONAL_REGIONS,
)
from database_setup import create_tables, get_connection  # noqa: E402
from database.sensor_repository import prepare_sensor_record  # noqa: E402
from exceptions import ModelPredictionError  # noqa: E402
from ml.prediction_service import get_prediction  # noqa: E402
from risk.risk_service import (  # noqa: E402
    evaluate_operational_risk,
    evaluate_precipitation_risk,
)


# ==========================================================
# Regras determinísticas por sensor
# ==========================================================
#
# Mesma lógica reproduzida em dashboard/app.py (calculate_sensor_risk),
# que por sua vez espelha o firmware do ESP32 (src/main.ino).

def calculate_sensor_risk(
    soil_moisture: float, pitch: float, roll: float, water_distance: float
) -> dict:

    if soil_moisture > 85:
        soil_risk = "CRITICAL"
    elif soil_moisture > 70:
        soil_risk = "HIGH"
    elif soil_moisture > 50:
        soil_risk = "MEDIUM"
    else:
        soil_risk = "LOW"

    absolute_pitch = abs(pitch)
    if absolute_pitch > 15:
        pitch_risk = "CRITICAL"
    elif absolute_pitch > 10:
        pitch_risk = "HIGH"
    elif absolute_pitch > 5:
        pitch_risk = "MEDIUM"
    else:
        pitch_risk = "LOW"

    absolute_roll = abs(roll)
    if absolute_roll > 15:
        roll_risk = "CRITICAL"
    elif absolute_roll > 10:
        roll_risk = "HIGH"
    elif absolute_roll > 5:
        roll_risk = "MEDIUM"
    else:
        roll_risk = "LOW"

    if water_distance < 20:
        water_risk = "CRITICAL"
    elif water_distance < 50:
        water_risk = "HIGH"
    elif water_distance <= 100:
        water_risk = "MEDIUM"
    else:
        water_risk = "LOW"

    risks = [soil_risk, pitch_risk, roll_risk, water_risk]

    if "CRITICAL" in risks:
        sensor_operational_risk = "CRITICAL"
    elif water_risk == "HIGH" and ("HIGH" in (pitch_risk, roll_risk)):
        sensor_operational_risk = "CRITICAL"
    elif soil_risk == "HIGH" and ("HIGH" in (pitch_risk, roll_risk)):
        sensor_operational_risk = "CRITICAL"
    elif risks.count("HIGH") >= 2:
        sensor_operational_risk = "CRITICAL"
    elif risks.count("MEDIUM") >= 2:
        sensor_operational_risk = "HIGH"
    elif "HIGH" in risks:
        sensor_operational_risk = "HIGH"
    elif "MEDIUM" in risks:
        sensor_operational_risk = "MEDIUM"
    else:
        sensor_operational_risk = "LOW"

    return {
        "soil_risk": soil_risk,
        "pitch_risk": pitch_risk,
        "roll_risk": roll_risk,
        "water_risk": water_risk,
        "sensor_operational_risk": sensor_operational_risk,
    }


# ==========================================================
# Geração de cenários
# ==========================================================

# Perfis de cenário para garantir uma mistura realista de níveis de
# risco (em vez de valores totalmente aleatórios, que tenderiam a
# concentrar tudo em MEDIUM).
SCENARIO_PROFILES = [
    # (peso, faixas de soil_moisture, pitch, roll, water_distance, precipitation_mm)
    (0.45, (10, 55), (-4, 4), (-4, 4), (150, 900), (0, 12)),      # calmo -> LOW
    (0.25, (40, 75), (-9, 9), (-9, 9), (60, 250), (5, 22)),        # moderado -> MEDIUM
    (0.20, (60, 90), (-14, 14), (-14, 14), (25, 90), (15, 35)),    # elevado -> HIGH
    (0.10, (75, 99), (-25, 25), (-25, 25), (5, 40), (30, 55)),     # crítico -> CRITICAL
]


def random_scenario(rng: random.Random) -> dict:
    weights = [profile[0] for profile in SCENARIO_PROFILES]
    profile = rng.choices(SCENARIO_PROFILES, weights=weights, k=1)[0]

    _, soil_range, pitch_range, roll_range, water_range, precip_range = profile

    return {
        "soil_moisture": round(rng.uniform(*soil_range), 1),
        "pitch": round(rng.uniform(*pitch_range), 1),
        "roll": round(rng.uniform(*roll_range), 1),
        "water_distance": round(rng.uniform(*water_range), 1),
        "precipitation_mm": round(rng.uniform(*precip_range), 1),
    }


# ==========================================================
# Inserção direta (com created_at retroativo)
# ==========================================================
#
# save_sensor_record() sempre grava com a data/hora atual
# (created_at DEFAULT CURRENT_TIMESTAMP), o que é o comportamento
# correto para leituras reais. Para o seed, precisamos espalhar os
# registros nos últimos N dias (senão o gráfico de tendência mostra
# um único ponto), então montamos o registro com
# prepare_sensor_record (a mesma validação usada por
# save_sensor_record) e inserimos com um created_at escolhido.

def insert_with_backdated_timestamp(
    cursor, record: dict, region: str, equipment_id: str,
    operation_type: str, created_at: datetime,
) -> None:

    cursor.execute(
        """
        INSERT INTO sensor_readings (
            soil_moisture, pitch, roll, water_distance, precipitation_mm,
            soil_risk, pitch_risk, roll_risk, water_risk, precipitation_risk,
            sensor_operational_risk, operational_risk,
            predicted_risk, predictive_risk_score,
            region, equipment_id, operation_type, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            record["soil_moisture"], record["pitch"], record["roll"],
            record["water_distance"], record["precipitation_mm"],
            record["soil_risk"], record["pitch_risk"], record["roll_risk"],
            record["water_risk"], record["precipitation_risk"],
            record["sensor_operational_risk"], record["operational_risk"],
            record["predicted_risk"], record["predictive_risk_score"],
            region, equipment_id, operation_type,
            created_at.strftime("%Y-%m-%d %H:%M:%S"),
        ),
    )


def seed(n: int, days: int, reset: bool, seed_value: int) -> int:

    create_tables()

    connection = get_connection()

    if reset:
        connection.execute("DELETE FROM sensor_readings")
        connection.commit()
        print("Tabela sensor_readings limpa (--reset).")

    rng = random.Random(seed_value)
    cursor = connection.cursor()
    inserted = 0
    skipped = 0

    for _ in range(n):

        scenario = random_scenario(rng)

        sensor_risks = calculate_sensor_risk(
            soil_moisture=scenario["soil_moisture"],
            pitch=scenario["pitch"],
            roll=scenario["roll"],
            water_distance=scenario["water_distance"],
        )

        precipitation_risk = evaluate_precipitation_risk(
            scenario["precipitation_mm"]
        )

        operational_risk = evaluate_operational_risk(
            sensor_operational_risk=sensor_risks["sensor_operational_risk"],
            precipitation_risk=precipitation_risk,
            soil_risk=sensor_risks["soil_risk"],
            pitch_risk=sensor_risks["pitch_risk"],
            roll_risk=sensor_risks["roll_risk"],
            water_risk=sensor_risks["water_risk"],
        )

        try:
            prediction = get_prediction(scenario)
        except ModelPredictionError as error:
            print(
                "Não foi possível gerar a previsão (modelo treinado?): "
                f"{error}"
            )
            print(
                "Rode a opção '3 - Treinar Modelo' do menu antes de "
                "usar este script."
            )
            raise SystemExit(1) from error

        readings = {
            **scenario,
            **sensor_risks,
            "precipitation_risk": precipitation_risk,
            "operational_risk": operational_risk,
            "predicted_risk": prediction["predicted_risk"],
            "predictive_risk_score": prediction["predictive_risk_score"],
        }

        # Reaproveita a mesma validação usada por save_sensor_record,
        # garantindo que o dado gerado é tão "válido" quanto uma
        # leitura real.
        record = prepare_sensor_record(readings)

        region = rng.choice(OPERATIONAL_REGIONS)
        equipment_id = rng.choice(EQUIPMENT_IDS[:6])
        operation_type = rng.choice(OPERATION_TYPES)

        created_at = datetime.now() - timedelta(
            days=rng.uniform(0, days),
            hours=rng.uniform(0, 23),
            minutes=rng.uniform(0, 59),
        )

        insert_with_backdated_timestamp(
            cursor, record, region, equipment_id, operation_type, created_at
        )

        inserted += 1

    connection.commit()
    connection.close()

    return inserted


def main() -> None:

    parser = argparse.ArgumentParser(
        description=(
            "Popula sensor_readings com leituras de demonstração "
            "(mesma validação e mesmo modelo treinado da aplicação, "
            "sem depender do Wokwi)."
        )
    )

    parser.add_argument(
        "--n", type=int, default=60,
        help="Quantidade de leituras a gerar (padrão: 60).",
    )
    parser.add_argument(
        "--days", type=int, default=21,
        help="Espalha as leituras nos últimos N dias (padrão: 21).",
    )
    parser.add_argument(
        "--reset", action="store_true",
        help="Apaga as leituras existentes antes de gerar novas.",
    )
    parser.add_argument(
        "--seed", type=int, default=42,
        help="Semente aleatória, para resultados reproduzíveis.",
    )

    args = parser.parse_args()

    inserted = seed(
        n=args.n, days=args.days, reset=args.reset, seed_value=args.seed
    )

    print(
        f"\n✅ {inserted} leitura(s) de demonstração inserida(s) em "
        f"sensor_readings, espalhadas nos últimos {args.days} dias."
    )
    print(
        "Abra o dashboard (opção '5' do menu) para ver o histórico, "
        "os filtros, a tendência e os alertas com esses dados."
    )


if __name__ == "__main__":
    main()