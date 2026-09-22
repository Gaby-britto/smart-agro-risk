"""
Testes unitários e de integração leve para
src/ml/prediction_service.py.

Não dependem do modelo real do projeto (models/operational_risk_model.joblib):
um pequeno pipeline scikit-learn é treinado em memória e salvo em um
diretório temporário, apenas para exercitar a integração com o
código de previsão. Isso torna os testes rápidos e independentes de
qualquer artefato específico de uma Sprint.
"""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import _pathsetup  # noqa: F401

import joblib
import pandas as pd
from sklearn.dummy import DummyClassifier

import ml.prediction_service as prediction_service
from exceptions import DataValidationError, ModelPredictionError


def _build_dummy_pipeline():
    """
    Constrói um classificador mínimo, apenas para validar a
    integração (formato de entrada/saída) entre prediction_service
    e um pipeline scikit-learn - não a qualidade preditiva do
    modelo, que é responsabilidade de src/model.py.
    """

    features = pd.DataFrame(
        {
            "soil_moisture": [10.0, 90.0, 50.0, 60.0],
            "pitch": [0.0, 20.0, 5.0, 5.0],
            "roll": [0.0, 5.0, 2.0, 2.0],
            "water_distance": [500.0, 10.0, 200.0, 200.0],
            "precipitation_mm": [0.0, 60.0, 10.0, 10.0],
        }
    )
    labels = ["LOW", "CRITICAL", "LOW", "MEDIUM"]

    model = DummyClassifier(strategy="most_frequent")
    model.fit(features, labels)

    return model


class PredictionServiceTestCase(unittest.TestCase):
    """Classe base que disponibiliza um modelo falso em MODEL_PATH."""

    def setUp(self):
        self._temporary_directory = TemporaryDirectory()
        self.addCleanup(self._temporary_directory.cleanup)

        model_path = Path(self._temporary_directory.name) / "model.joblib"
        joblib.dump(_build_dummy_pipeline(), model_path)

        self._original_model_path = prediction_service.MODEL_PATH
        prediction_service.MODEL_PATH = model_path
        self.addCleanup(self._restore_model_path)

    def _restore_model_path(self):
        prediction_service.MODEL_PATH = self._original_model_path

    def sample_reading(self, **overrides):
        reading = {
            "soil_moisture": 55.0,
            "pitch": 4.0,
            "roll": 1.0,
            "water_distance": 220.0,
            "precipitation_mm": 8.0,
        }
        reading.update(overrides)
        return reading


class LoadModelTests(unittest.TestCase):

    def test_missing_model_file_raises_model_prediction_error(self):
        # Se o arquivo do modelo treinado não existir (ex.: o
        # treinamento ainda não foi executado), load_model deve
        # levantar um erro claro orientando o usuário a treinar o
        # modelo, em vez de um FileNotFoundError genérico.

        original_path = prediction_service.MODEL_PATH
        prediction_service.MODEL_PATH = Path("/caminho/que/nao/existe.joblib")

        try:
            with self.assertRaises(ModelPredictionError):
                prediction_service.load_model()
        finally:
            prediction_service.MODEL_PATH = original_path


class PreparePredictionDataTests(PredictionServiceTestCase):
    """
    Conversão de uma leitura (dict) no DataFrame de uma linha que o
    modelo espera receber.
    """

    def test_returns_dataframe_with_expected_columns(self):
        # Caminho feliz: uma leitura completa deve virar um DataFrame
        # de uma única linha, com exatamente as colunas na ordem
        # esperada pelo modelo (MODEL_FEATURES).

        dataframe = prediction_service.prepare_prediction_data(
            self.sample_reading()
        )

        self.assertEqual(
            list(dataframe.columns),
            prediction_service.MODEL_FEATURES,
        )
        self.assertEqual(len(dataframe), 1)

    def test_missing_feature_raises_data_validation_error(self):
        # Se faltar qualquer uma das variáveis exigidas pelo modelo, a
        # previsão não deve nem ser tentada - o erro é levantado antes
        # de chamar o modelo.

        reading = self.sample_reading()
        del reading["pitch"]

        with self.assertRaises(DataValidationError):
            prediction_service.prepare_prediction_data(reading)

    def test_out_of_range_value_is_clamped_instead_of_raising(self):
        # Um valor fisicamente implausível (ex.: 250% de umidade do
        # solo) não deve impedir a previsão: o valor é ajustado ao
        # limite plausível antes de alimentar o modelo, mantendo o
        # sistema operacional mesmo diante de ruído do sensor.

        dataframe = prediction_service.prepare_prediction_data(
            self.sample_reading(soil_moisture=250.0)
        )

        self.assertEqual(dataframe.loc[0, "soil_moisture"], 100.0)

    def test_nan_value_raises_data_validation_error(self):
        # Ao contrário do valor fora de faixa (que é ajustável), um
        # valor NaN indica uma leitura estruturalmente corrompida e
        # deve ser rejeitado com erro, não silenciosamente ignorado.

        with self.assertRaises(DataValidationError):
            prediction_service.prepare_prediction_data(
                self.sample_reading(pitch=float("nan"))
            )


class RiskScoreTests(unittest.TestCase):
    """Cálculo do score preditivo (0-100) a partir das probabilidades."""

    def test_calculate_predictive_risk_score(self):
        # Testa a média ponderada pelas probabilidades de cada classe
        # (caso típico) e o limite superior da escala (100, quando a
        # probabilidade de CRITICAL é 100%) - as duas pontas do mesmo
        # cálculo, agrupadas no mesmo teste.

        typical_score = prediction_service.calculate_predictive_risk_score(
            {"LOW": 0.5, "MEDIUM": 0.5, "HIGH": 0.0, "CRITICAL": 0.0}
        )
        # 0.5 * 0 + 0.5 * 33.33 = 16.665, que round() (arredondamento
        # bancário sobre a representação binária do float) resolve
        # para 16.66 - por isso a comparação usa uma tolerância em
        # vez de um valor fixo de duas casas decimais.
        self.assertAlmostEqual(typical_score, 16.665, places=1)

        maximum_score = prediction_service.calculate_predictive_risk_score(
            {"CRITICAL": 1.0}
        )
        self.assertEqual(maximum_score, 100.0)

    def test_calculate_predictive_risk_scores_batch(self):
        # A versão em lote deve aplicar exatamente a mesma lógica do
        # cálculo individual a cada linha de probabilidades - testada
        # separadamente por operar sobre uma matriz (usada pelo
        # dashboard), e não sobre um único dicionário.

        scores = prediction_service.calculate_predictive_risk_scores(
            probabilities=[[1.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 1.0]],
            classes=["LOW", "MEDIUM", "HIGH", "CRITICAL"],
        )
        self.assertEqual(scores, [0.0, 100.0])


class GetPredictionTests(PredictionServiceTestCase):

    def test_result_contains_expected_keys(self):
        # get_prediction combina classe prevista, score e
        # probabilidades em um único resultado - este teste garante
        # que as três chaves usadas pelo restante da aplicação (menu e
        # dashboard) sempre estão presentes.

        result = prediction_service.get_prediction(self.sample_reading())

        self.assertIn("predicted_risk", result)
        self.assertIn("predictive_risk_score", result)
        self.assertIn("risk_probabilities", result)
        self.assertIsInstance(result["predicted_risk"], str)


class ValidatePredictionDataframeTests(unittest.TestCase):

    def test_validates_column_presence(self):
        # Testa os dois lados da mesma verificação: um DataFrame sem
        # as colunas exigidas deve ser rejeitado, e um DataFrame
        # completo deve passar sem levantar exceção.

        incomplete_dataframe = pd.DataFrame({"soil_moisture": [10.0]})
        with self.assertRaises(DataValidationError):
            prediction_service.validate_prediction_dataframe(incomplete_dataframe)

        complete_dataframe = pd.DataFrame(
            {feature: [0.0] for feature in prediction_service.MODEL_FEATURES}
        )
        prediction_service.validate_prediction_dataframe(complete_dataframe)


class PredictDataframeTests(PredictionServiceTestCase):
    """Previsão em lote (usada pelo dashboard sobre o dataset)."""

    def _sample_dataframe(self):
        return pd.DataFrame(
            {
                "soil_moisture": [40.0, 40.0, 90.0],
                "pitch": [2.0, 2.0, 5.0],
                "roll": [1.0, 1.0, 1.0],
                "water_distance": [300.0, 300.0, 50.0],
                "precipitation_mm": [5.0, 5.0, 60.0],
            }
        )

    def test_enriched_dataframe_has_new_columns(self):
        # O DataFrame resultante deve conter, além das colunas
        # originais, as previsões (predicted_risk,
        # predictive_risk_score) e a coluna auxiliar
        # absolute_inclination usada pelo dashboard.

        enriched = prediction_service.predict_dataframe(
            self._sample_dataframe()
        )

        self.assertIn("predicted_risk", enriched.columns)
        self.assertIn("predictive_risk_score", enriched.columns)
        self.assertIn("absolute_inclination", enriched.columns)

    def test_duplicate_rows_are_removed_before_prediction(self):
        # Um arquivo em lote com linhas duplicadas (situação comum em
        # exportações de dados) deve ser limpo antes da previsão - este
        # teste usa return_report=True para conferir que a duplicidade
        # foi contabilizada e efetivamente removida.

        enriched, report = prediction_service.predict_dataframe(
            self._sample_dataframe(),
            return_report=True,
        )

        # As duas primeiras linhas do dataset de exemplo são
        # idênticas - a duplicidade deve ser removida antes da
        # previsão.
        self.assertEqual(report["duplicates_removed"], 1)
        self.assertEqual(len(enriched), 2)

    def test_all_rows_invalid_raises_data_validation_error(self):
        # Se, depois da limpeza, não sobrar nenhuma linha aproveitável
        # (ex.: um arquivo totalmente vazio ou corrompido), a função
        # deve avisar claramente em vez de tentar prever sobre um
        # DataFrame vazio.

        dataframe = pd.DataFrame(
            {
                "soil_moisture": [None],
                "pitch": [None],
                "roll": [None],
                "water_distance": [None],
                "precipitation_mm": [None],
            }
        )

        with self.assertRaises(DataValidationError):
            prediction_service.predict_dataframe(dataframe)


if __name__ == "__main__":
    unittest.main()
