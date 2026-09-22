"""
Testes de integração para a persistência em banco de dados
(src/database_setup.py + database/sensor_repository.py).

Utilizam um arquivo SQLite temporário (nunca o banco real do
projeto) para validar:

- a criação das tabelas;
- o fluxo completo de gravação de um snapshot operacional válido;
- a rejeição de registros incompletos ou com dados inconsistentes
  antes de qualquer escrita no banco;
- que o ajuste (clamp) de um valor fora de faixa não impede a
  gravação, apenas corrige o valor persistido;
- que apenas os campos previstos são persistidos.
"""

import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import _pathsetup  # noqa: F401

import database_setup
from database.sensor_repository import (
    PERSISTED_FIELDS,
    prepare_sensor_record,
    save_sensor_record,
)
from exceptions import DataValidationError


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


class DatabaseIntegrationTests(unittest.TestCase):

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

    def _count_rows(self) -> int:
        connection = sqlite3.connect(self._database_path)
        try:
            cursor = connection.execute(
                "SELECT COUNT(*) FROM sensor_readings"
            )
            return cursor.fetchone()[0]
        finally:
            connection.close()

    def test_create_tables_creates_the_database_file(self):
        # create_tables (chamada pela opção '4 - Preparar Banco de
        # Dados' do menu) deve criar o arquivo .db no caminho
        # configurado, mesmo que ele ainda não exista.

        self.assertTrue(self._database_path.exists())

    def test_save_sensor_record_persists_a_valid_reading(self):
        # Caminho feliz: uma leitura válida e completa deve resultar em
        # exatamente uma linha nova na tabela sensor_readings.

        save_sensor_record(_valid_reading())
        self.assertEqual(self._count_rows(), 1)

    def test_invalid_or_incomplete_readings_are_rejected_before_writing(self):
        # Duas formas diferentes de dado inválido - um campo obrigatório
        # ausente e um rótulo de risco fora do enum esperado - devem
        # ser rejeitadas com DataValidationError, e nenhuma delas pode
        # chegar a gravar uma linha no banco: a validação acontece
        # antes de qualquer acesso à conexão SQLite.

        reading_missing_field = _valid_reading()
        del reading_missing_field["pitch"]

        with self.assertRaises(DataValidationError):
            prepare_sensor_record(reading_missing_field)

        reading_with_invalid_label = _valid_reading(operational_risk="MUITO_ALTO")

        with self.assertRaises(DataValidationError):
            save_sensor_record(reading_with_invalid_label)

        self.assertEqual(self._count_rows(), 0)

    def test_out_of_range_numeric_value_is_clamped_and_still_persisted(self):
        # Ao contrário de um rótulo de risco inválido, um valor
        # numérico fora do intervalo plausível (aqui, uma umidade do
        # solo de 500%) não impede a gravação: o valor é ajustado ao
        # limite antes de ser salvo, e é esse valor ajustado que deve
        # aparecer no banco.

        save_sensor_record(_valid_reading(soil_moisture=500.0))

        connection = sqlite3.connect(self._database_path)
        try:
            row = connection.execute(
                "SELECT soil_moisture FROM sensor_readings"
            ).fetchone()
        finally:
            connection.close()

        self.assertEqual(row[0], 100.0)

    def test_persisted_record_contains_exactly_the_expected_fields(self):
        # prepare_sensor_record deve selecionar exatamente os campos
        # listados em PERSISTED_FIELDS - nem a mais (ex.: o dicionário
        # risk_probabilities, que só existe em memória) nem a menos -
        # garantindo que o esquema da tabela e o dado gravado
        # permaneçam alinhados.

        record = prepare_sensor_record(_valid_reading())
        self.assertEqual(set(record.keys()), set(PERSISTED_FIELDS))


if __name__ == "__main__":
    unittest.main()
