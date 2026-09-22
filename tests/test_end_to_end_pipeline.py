"""
Teste de integração de ponta a ponta (item "fluxo reproduzível" dos
requisitos técnicos da Sprint 4).

Simula uma leitura completa do sistema sem depender de hardware
real (ESP32/Wokwi) nem da API climática externa:

    leitura simulada do ESP32
        -> dados climáticos (mockados)
        -> regras determinísticas de risco (src/risk/risk_service.py)
        -> previsão de Machine Learning (modelo scikit-learn de teste)
        -> persistência em um banco SQLite temporário

O objetivo não é validar a qualidade preditiva do modelo (isso é
responsabilidade de src/model.py e da avaliação feita na etapa de
treinamento), e sim comprovar que os componentes se encaixam e que
o fluxo é reproduzível de forma determinística - executá-lo duas
vezes com a mesma entrada produz o mesmo resultado.
"""

import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import _pathsetup  # noqa: F401

import joblib
import pandas as pd
from sklearn.dummy import DummyClassifier

import database_setup
import ml.prediction_service as prediction_service
from database.sensor_repository import save_sensor_record
from risk.risk_service import (
    evaluate_operational_risk,
    evaluate_precipitation_risk,
)


def _build_dummy_pipeline():
    features = pd.DataFrame(
        {
            "soil_moisture": [10.0, 90.0],
            "pitch": [0.0, 20.0],
            "roll": [0.0, 5.0],
            "water_distance": [500.0, 10.0],
            "precipitation_mm": [0.0, 60.0],
        }
    )
    labels = ["LOW", "CRITICAL"]

    model = DummyClassifier(strategy="most_frequent")
    model.fit(features, labels)
    return model


class EndToEndPipelineTests(unittest.TestCase):

    def setUp(self):
        self._temporary_directory = TemporaryDirectory()
        self.addCleanup(self._temporary_directory.cleanup)

        temporary_directory = Path(self._temporary_directory.name)

        # Banco de dados temporário.
        self._original_database_path = database_setup.DATABASE_PATH
        database_setup.DATABASE_PATH = temporary_directory / "e2e.db"
        self.addCleanup(self._restore_database_path)
        database_setup.create_tables()

        # Modelo de Machine Learning de teste.
        self._original_model_path = prediction_service.MODEL_PATH
        model_path = temporary_directory / "model.joblib"
        joblib.dump(_build_dummy_pipeline(), model_path)
        prediction_service.MODEL_PATH = model_path
        self.addCleanup(self._restore_model_path)

    def _restore_database_path(self):
        database_setup.DATABASE_PATH = self._original_database_path

    def _restore_model_path(self):
        prediction_service.MODEL_PATH = self._original_model_path

    def _run_pipeline(self, esp32_reading: dict, precipitation_mm: float) -> dict:
        """
        Reproduz o mesmo encadeamento realizado por
        ``sensors/serial_sensor_reader.py`` e
        ``menu.show_sensor_readings``, sem depender de hardware ou
        rede: recebe uma leitura já interpretada do ESP32 e uma
        precipitação simulada (no lugar da API climática).
        """

        readings = dict(esp32_reading)

        precipitation_risk = evaluate_precipitation_risk(precipitation_mm)
        readings["precipitation_mm"] = precipitation_mm
        readings["precipitation_risk"] = precipitation_risk

        readings["operational_risk"] = evaluate_operational_risk(
            sensor_operational_risk=readings["sensor_operational_risk"],
            precipitation_risk=precipitation_risk,
            soil_risk=readings["soil_risk"],
            pitch_risk=readings["pitch_risk"],
            roll_risk=readings["roll_risk"],
            water_risk=readings["water_risk"],
        )

        prediction = prediction_service.get_prediction(readings)
        readings["predicted_risk"] = prediction["predicted_risk"]
        readings["predictive_risk_score"] = prediction["predictive_risk_score"]

        save_sensor_record(readings)

        return readings

    def test_pipeline_runs_end_to_end_and_persists_the_result(self):
        # Roda o fluxo completo (leitura -> clima -> risco -> ML ->
        # gravação) uma única vez, com um cenário tranquilo (tudo LOW),
        # e confirma que o resultado é coerente e que exatamente uma
        # linha foi gravada no banco temporário - a prova de que os
        # componentes se encaixam de ponta a ponta.

        esp32_reading = {
            "soil_moisture": 30.0,
            "pitch": 2.0,
            "roll": 1.0,
            "water_distance": 300.0,
            "soil_risk": "LOW",
            "pitch_risk": "LOW",
            "roll_risk": "LOW",
            "water_risk": "LOW",
            "sensor_operational_risk": "LOW",
        }

        result = self._run_pipeline(esp32_reading, precipitation_mm=5.0)

        self.assertEqual(result["operational_risk"], "LOW")
        self.assertIn(result["predicted_risk"], {"LOW", "CRITICAL"})

        connection = sqlite3.connect(database_setup.DATABASE_PATH)
        try:
            row_count = connection.execute(
                "SELECT COUNT(*) FROM sensor_readings"
            ).fetchone()[0]
        finally:
            connection.close()

        self.assertEqual(row_count, 1)

    def test_pipeline_is_deterministic_for_the_same_input(self):
        # Roda o MESMO cenário (agora um caso crítico) duas vezes
        # seguidas e compara os dois resultados: o fluxo não pode
        # depender de estado escondido ou de acaso - a mesma entrada
        # sempre deve produzir o mesmo risco operacional e a mesma
        # previsão. Também confirma, com um cenário diferente do teste
        # anterior, que sensores em condição crítica realmente resultam
        # em risco operacional CRITICAL.

        esp32_reading = {
            "soil_moisture": 88.0,
            "pitch": 18.0,
            "roll": 4.0,
            "water_distance": 15.0,
            "soil_risk": "CRITICAL",
            "pitch_risk": "CRITICAL",
            "roll_risk": "LOW",
            "water_risk": "HIGH",
            "sensor_operational_risk": "CRITICAL",
        }

        first_result = self._run_pipeline(esp32_reading, precipitation_mm=60.0)
        second_result = self._run_pipeline(esp32_reading, precipitation_mm=60.0)

        self.assertEqual(
            first_result["operational_risk"],
            second_result["operational_risk"],
        )
        self.assertEqual(
            first_result["predicted_risk"],
            second_result["predicted_risk"],
        )
        # Um cenário crítico nos sensores deve resultar em risco
        # operacional crítico, independentemente do modelo de ML.
        self.assertEqual(first_result["operational_risk"], "CRITICAL")


if __name__ == "__main__":
    unittest.main()
