"""
Testes unitários para src/validation.py.

Cobrem a validação/ajuste de valores numéricos individuais, a
validação de rótulos de risco e a limpeza de DataFrames (item 3 do
plano da Sprint 4: tratamento de missing values, duplicidades e
dados inconsistentes).

Assim como em test_risk_service.py, casos que exercitam a mesma
função e a mesma lógica de decisão - variando apenas o valor de
entrada - foram agrupados com ``subTest`` em vez de um método de
teste por valor, para não inflar a suíte com repetições da mesma
verificação.
"""

import math
import unittest

import _pathsetup  # noqa: F401

import pandas as pd

from exceptions import DataValidationError
from validation import (
    clamp_numeric_field,
    clean_dataframe,
    format_cleaning_report,
    validate_risk_label,
    validate_sensor_reading,
)


class ClampNumericFieldTests(unittest.TestCase):
    """Validação/ajuste de um único valor numérico de sensor."""

    def test_clamping_behavior_at_and_around_the_valid_range(self):
        # Um valor dentro do intervalo plausível deve ser devolvido sem
        # alteração; um valor abaixo ou acima do intervalo deve ser
        # ajustado (clipado) para o limite mais próximo, em vez de
        # gerar erro - é assim que o sistema absorve ruído de sensor
        # sem quebrar o fluxo.

        cases = [
            ("water_distance", -10.0, 0.0),     # abaixo do limite -> clipa no mínimo
            ("soil_moisture", 42.5, 42.5),       # dentro do limite -> inalterado
            ("soil_moisture", 150.0, 100.0),     # acima do limite -> clipa no máximo
        ]

        for field_name, raw_value, expected_value in cases:
            with self.subTest(field_name=field_name, raw_value=raw_value):
                self.assertEqual(
                    clamp_numeric_field(field_name, raw_value),
                    expected_value,
                )

    def test_numeric_string_is_converted_before_validation(self):
        # Valores recebidos como texto numérico (comum em leituras
        # Serial e em CSVs) devem ser convertidos para float
        # normalmente antes de aplicar as regras de intervalo.

        self.assertEqual(clamp_numeric_field("pitch", "12.3"), 12.3)

    def test_structurally_invalid_values_raise_data_validation_error(self):
        # Valores que não representam uma leitura válida de forma
        # alguma - texto não numérico, ausência de valor (None) ou os
        # casos especiais NaN/infinito, que float() aceita
        # silenciosamente - devem ser rejeitados com uma exceção clara,
        # em vez de contaminar o restante do processamento com um
        # número sem sentido.

        invalid_values = ["abc", None, float("nan"), float("inf"), float("-inf")]

        for invalid_value in invalid_values:
            with self.subTest(invalid_value=invalid_value):
                with self.assertRaises(DataValidationError):
                    clamp_numeric_field("pitch", invalid_value)

    def test_field_without_declared_range_is_passed_through(self):
        # Campos que não possuem um intervalo físico definido em
        # NUMERIC_FIELD_RANGES (ex.: predictive_risk_score) devem ser
        # apenas convertidos para float, sem nenhum ajuste de limite.

        self.assertEqual(
            clamp_numeric_field("predictive_risk_score", 42.0),
            42.0,
        )


class ValidateRiskLabelTests(unittest.TestCase):
    """Validação de um campo de classificação de risco (texto)."""

    def test_valid_label_is_normalized_to_uppercase(self):
        # Um rótulo de risco válido, mesmo em minúsculas, deve ser
        # aceito e normalizado para maiúsculas, garantindo consistência
        # antes da persistência ou exibição.

        self.assertEqual(
            validate_risk_label("operational_risk", "medium"),
            "MEDIUM",
        )

    def test_unknown_or_wrong_type_values_raise(self):
        # Um valor que não pertence ao enum LOW/MEDIUM/HIGH/CRITICAL -
        # seja uma string desconhecida ou um tipo totalmente diferente
        # (ex.: um número) - não pode ser "corrigido" automaticamente
        # como um valor numérico fora de faixa: deve ser rejeitado.

        for invalid_value in ["SEVERO", 3]:
            with self.subTest(invalid_value=invalid_value):
                with self.assertRaises(DataValidationError):
                    validate_risk_label("operational_risk", invalid_value)


class ValidateSensorReadingTests(unittest.TestCase):
    """Validação/normalização de um snapshot operacional completo."""

    def _sample_reading(self, **overrides):
        reading = {
            "soil_moisture": 40.0,
            "pitch": 5.0,
            "roll": -2.0,
            "water_distance": 150.0,
            "precipitation_mm": 10.0,
            "soil_risk": "low",
            "pitch_risk": "LOW",
            "roll_risk": "LOW",
            "water_risk": "LOW",
            "precipitation_risk": "LOW",
            "sensor_operational_risk": "LOW",
            "operational_risk": "LOW",
            "predicted_risk": "LOW",
            "predictive_risk_score": 12.5,
        }
        reading.update(overrides)
        return reading

    def test_returns_a_sanitized_copy_without_mutating_the_input(self):
        # Uma única chamada a validate_sensor_reading precisa satisfazer
        # duas garantias ao mesmo tempo: (1) o dicionário original
        # passado pelo chamador não pode ser alterado (para não haver
        # efeitos colaterais inesperados em quem já segura essa
        # referência) e (2) a cópia retornada deve vir com os valores
        # ajustados aos limites plausíveis e os rótulos de risco
        # normalizados em maiúsculas.

        original = self._sample_reading(soil_moisture=999.0, soil_risk="low")
        sanitized = validate_sensor_reading(original)

        self.assertEqual(original["soil_moisture"], 999.0)
        self.assertEqual(original["soil_risk"], "low")

        self.assertEqual(sanitized["soil_moisture"], 100.0)
        self.assertEqual(sanitized["soil_risk"], "LOW")

    def test_invalid_risk_field_raises(self):
        # Se qualquer campo de risco do snapshot contiver um valor fora
        # do enum esperado, a validação deve falhar - impedindo que um
        # dado corrompido chegue a ser persistido no banco.

        with self.assertRaises(DataValidationError):
            validate_sensor_reading(
                self._sample_reading(operational_risk="UNKNOWN")
            )


class CleanDataframeTests(unittest.TestCase):
    """
    Limpeza de DataFrames em lote (dataset de treino ou previsão em
    lote), cobrindo duplicidades, valores ausentes e inconsistentes.
    """

    def setUp(self):
        self.numeric_columns = ["soil_moisture", "pitch"]

    def test_missing_required_column_raises(self):
        # Um arquivo sem as colunas exigidas pelo modelo é um problema
        # estrutural que não pode ser "limpo" - deve ser rejeitado
        # imediatamente, antes de qualquer outra etapa de limpeza.

        dataframe = pd.DataFrame({"soil_moisture": [10.0, 20.0]})

        with self.assertRaises(DataValidationError):
            clean_dataframe(
                dataframe,
                numeric_columns=self.numeric_columns,
            )

    def test_duplicates_are_removed(self):
        # Linhas totalmente duplicadas (ex.: um mesmo registro enviado
        # ou lido duas vezes) devem ser removidas, e a quantidade
        # removida deve aparecer no relatório de limpeza.

        dataframe = pd.DataFrame(
            {
                "soil_moisture": [10.0, 10.0, 20.0],
                "pitch": [1.0, 1.0, 2.0],
            }
        )

        cleaned, report = clean_dataframe(
            dataframe,
            numeric_columns=self.numeric_columns,
        )

        self.assertEqual(len(cleaned), 2)
        self.assertEqual(report["duplicates_removed"], 1)

    def test_non_numeric_values_are_coerced_to_missing(self):
        # Um valor não numérico em uma coluna que deveria ser numérica
        # (ex.: erro de digitação ou de sensor em um CSV) não deve
        # derrubar o processamento: ele é convertido em ausente (NaN),
        # que o SimpleImputer do pipeline de ML já sabe tratar.

        dataframe = pd.DataFrame(
            {
                "soil_moisture": [10.0, "não é número"],
                "pitch": [1.0, 2.0],
            }
        )

        cleaned, report = clean_dataframe(
            dataframe,
            numeric_columns=self.numeric_columns,
            drop_rows_missing_all=False,
        )

        self.assertTrue(math.isnan(cleaned.loc[1, "soil_moisture"]))
        self.assertEqual(report["non_numeric_coerced"]["soil_moisture"], 1)

    def test_out_of_range_values_are_clipped(self):
        # Valores numéricos válidos, mas fora do intervalo fisicamente
        # plausível, devem ser ajustados aos limites (mesma lógica de
        # clamp_numeric_field, aqui aplicada a uma coluna inteira) e a
        # quantidade de ajustes deve constar no relatório.

        dataframe = pd.DataFrame(
            {
                "soil_moisture": [150.0, -30.0],
                "pitch": [1.0, 2.0],
            }
        )

        cleaned, report = clean_dataframe(
            dataframe,
            numeric_columns=self.numeric_columns,
        )

        self.assertEqual(cleaned.loc[0, "soil_moisture"], 100.0)
        self.assertEqual(cleaned.loc[1, "soil_moisture"], 0.0)
        self.assertEqual(report["out_of_range_clipped"]["soil_moisture"], 2)

    def test_rows_are_dropped_only_when_all_numeric_values_are_missing(self):
        # Testa os dois lados da mesma decisão: uma linha SEM nenhum
        # valor numérico válido não tem informação alguma para
        # processar e deve ser descartada; já uma linha com apenas
        # ALGUNS valores ausentes deve ser mantida, pois o
        # SimpleImputer do pipeline consegue preencher o que falta a
        # partir das demais linhas.

        fully_missing_row = pd.DataFrame(
            {
                "soil_moisture": [10.0, None],
                "pitch": [1.0, None],
            }
        )

        cleaned, report = clean_dataframe(
            fully_missing_row,
            numeric_columns=self.numeric_columns,
            drop_rows_missing_all=True,
        )

        self.assertEqual(len(cleaned), 1)
        self.assertEqual(report["rows_dropped_all_missing"], 1)

        partially_missing_row = pd.DataFrame(
            {
                "soil_moisture": [10.0, None],
                "pitch": [1.0, 2.0],
            }
        )

        cleaned, report = clean_dataframe(
            partially_missing_row,
            numeric_columns=self.numeric_columns,
            drop_rows_missing_all=True,
        )

        self.assertEqual(len(cleaned), 2)
        self.assertEqual(report["rows_dropped_all_missing"], 0)

    def test_report_can_be_formatted_as_text(self):
        # format_cleaning_report deve transformar o relatório (um
        # dicionário) em um texto legível, pronto para ser exibido no
        # menu ou no dashboard - testado separadamente por ser uma
        # função de apresentação, e não de limpeza de dados.

        dataframe = pd.DataFrame(
            {
                "soil_moisture": [10.0, 10.0],
                "pitch": [1.0, 1.0],
            }
        )

        _, report = clean_dataframe(
            dataframe,
            numeric_columns=self.numeric_columns,
        )

        text = format_cleaning_report(report)
        self.assertIn("Registros recebidos", text)
        self.assertIn("Duplicidades removidas", text)


if __name__ == "__main__":
    unittest.main()
