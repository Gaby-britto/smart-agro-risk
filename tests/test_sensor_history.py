"""
Testes de integração para as capacidades adicionadas nesta Sprint
ao histórico real de leituras persistidas no banco:

- save_sensor_record passa a aceitar (e persistir) o contexto
  operacional (região, equipamento, tipo de operação), com
  valores padrão de src/config.py quando não informado;
- fetch_sensor_history, usada pelo dashboard para ler o histórico
  real (em vez do dataset de treinamento) e alimentar os filtros
  de segmentação, a tendência de risco e os alertas;
- a migração de um banco de dados criado antes desta Sprint (sem
  as colunas region/equipment_id/operation_type) não perde os
  dados já persistidos.

Utiliza um arquivo SQLite temporário (nunca o banco real do
projeto), seguindo o mesmo padrão de tests/test_database.py.
"""

import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import _pathsetup  # noqa: F401

import database_setup
import config
from database.sensor_repository import (
    fetch_sensor_history,
    save_sensor_record,
)


def _valid_reading(**overrides):
    reading = {
        "soil_moisture": 42.0,
        "pitch": 3.0,
        "roll": -1.0,
        "water_distance": 180.0,
        "precipitation_mm": 12.0,
        "soil_risk": "LOW",
        "pitch_risk": "LOW",
        "roll_risk": "LOW",
        "water_risk": "LOW",
        "precipitation_risk": "LOW",
        "sensor_operational_risk": "LOW",
        "operational_risk": "LOW",
        "predicted_risk": "LOW",
        "predictive_risk_score": 8.42,
    }
    reading.update(overrides)
    return reading


class SensorHistoryTests(unittest.TestCase):

    def setUp(self):
        self._temporary_directory = TemporaryDirectory()
        self.addCleanup(self._temporary_directory.cleanup)

        self._database_path = (
            Path(self._temporary_directory.name) / "test_agroguardian.db"
        )

        self._original_database_path = database_setup.DATABASE_PATH
        database_setup.DATABASE_PATH = self._database_path
        self.addCleanup(self._restore_database_path)

        database_setup.create_tables()

    def _restore_database_path(self):
        database_setup.DATABASE_PATH = self._original_database_path

    def test_save_sensor_record_persists_the_informed_context(self):
        save_sensor_record(
            _valid_reading(),
            region="Sul",
            equipment_id="EQ-03",
            operation_type="Pulverização",
        )

        history = fetch_sensor_history()

        self.assertEqual(len(history), 1)
        self.assertEqual(history.iloc[0]["region"], "Sul")
        self.assertEqual(history.iloc[0]["equipment_id"], "EQ-03")
        self.assertEqual(history.iloc[0]["operation_type"], "Pulverização")

    def test_save_sensor_record_falls_back_to_default_context(self):
        # Quando o menu ainda não teve o contexto selecionado pelo
        # usuário, a leitura não pode deixar de ser salva - os
        # valores padrão de src/config.py são usados.
        save_sensor_record(_valid_reading())

        history = fetch_sensor_history()

        self.assertEqual(history.iloc[0]["region"], config.DEFAULT_REGION)
        self.assertEqual(
            history.iloc[0]["equipment_id"], config.DEFAULT_EQUIPMENT_ID
        )
        self.assertEqual(
            history.iloc[0]["operation_type"], config.DEFAULT_OPERATION_TYPE
        )

    def test_fetch_sensor_history_returns_empty_dataframe_when_no_readings(self):
        # Uma tabela recém-criada (nenhuma leitura ainda) não deve
        # levantar exceção - o dashboard depende desse
        # comportamento para mostrar um estado vazio amigável em
        # vez de quebrar.
        history = fetch_sensor_history()

        self.assertTrue(history.empty)

    def test_fetch_sensor_history_orders_readings_chronologically(self):
        save_sensor_record(_valid_reading(predictive_risk_score=10.0))
        save_sensor_record(_valid_reading(predictive_risk_score=20.0))
        save_sensor_record(_valid_reading(predictive_risk_score=30.0))

        history = fetch_sensor_history()

        self.assertEqual(
            history["predictive_risk_score"].tolist(), [10.0, 20.0, 30.0]
        )

    def test_fetch_sensor_history_respects_limit(self):
        for score in range(5):
            save_sensor_record(_valid_reading(predictive_risk_score=float(score)))

        history = fetch_sensor_history(limit=2)

        self.assertEqual(len(history), 2)


class LegacyDatabaseMigrationTests(unittest.TestCase):
    """
    Simula um banco de dados criado por uma versão anterior do
    projeto (Sprint 3), sem as colunas region/equipment_id/
    operation_type, para garantir que create_tables() migra o
    esquema sem apagar os dados já existentes.
    """

    def setUp(self):
        self._temporary_directory = TemporaryDirectory()
        self.addCleanup(self._temporary_directory.cleanup)

        self._database_path = (
            Path(self._temporary_directory.name) / "legacy_agroguardian.db"
        )

        self._create_legacy_schema_with_one_row()

        self._original_database_path = database_setup.DATABASE_PATH
        database_setup.DATABASE_PATH = self._database_path
        self.addCleanup(self._restore_database_path)

    def _restore_database_path(self):
        database_setup.DATABASE_PATH = self._original_database_path

    def _create_legacy_schema_with_one_row(self):
        connection = sqlite3.connect(self._database_path)

        try:
            connection.execute(
                """
                CREATE TABLE sensor_readings (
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
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

            connection.execute(
                """
                INSERT INTO sensor_readings (
                    soil_moisture, pitch, roll, water_distance,
                    precipitation_mm, soil_risk, pitch_risk, roll_risk,
                    water_risk, precipitation_risk,
                    sensor_operational_risk, operational_risk,
                    predicted_risk, predictive_risk_score
                ) VALUES (20, 1, 1, 10, 0, 'LOW', 'LOW', 'LOW', 'LOW',
                          'LOW', 'LOW', 'LOW', 'LOW', 5.0)
                """
            )

            connection.commit()

        finally:
            connection.close()

    def test_create_tables_migrates_legacy_schema_without_losing_data(self):
        database_setup.create_tables()

        history = fetch_sensor_history()

        self.assertEqual(len(history), 1)
        self.assertEqual(history.iloc[0]["predicted_risk"], "LOW")

        # As colunas novas existem e, para a linha antiga (que não
        # tinha esse contexto), aparecem como "Não informado" em vez
        # de nulas/NaN - o que evita quebrar os filtros do dashboard.
        self.assertEqual(history.iloc[0]["region"], "Não informado")
        self.assertEqual(history.iloc[0]["equipment_id"], "Não informado")
        self.assertEqual(history.iloc[0]["operation_type"], "Não informado")

    def test_create_tables_can_run_twice_without_error(self):
        # A opção '4 - Preparar Banco de Dados' do menu pode ser
        # executada mais de uma vez pelo usuário; a migração precisa
        # ser idempotente (não pode tentar adicionar a mesma coluna
        # duas vezes).
        database_setup.create_tables()

        try:
            database_setup.create_tables()
        except sqlite3.OperationalError as error:
            self.fail(
                "create_tables() não deveria falhar ao ser executada "
                f"novamente sobre um banco já migrado: {error}"
            )


if __name__ == "__main__":
    unittest.main()