"""
Teste de integração para a etapa de limpeza de dados utilizada por
src/model.py antes do treinamento (item 3 do plano da Sprint 4).

Em vez de importar src/model.py diretamente - que é um script que
executa o treinamento completo do RandomForest assim que é
importado, sem um bloco ``if __name__ == "__main__":`` -, este
teste reproduz exatamente a mesma sequência de limpeza (mesma
função ``clean_dataframe`` e mesmo filtro de rótulo inválido) sobre
um arquivo CSV pequeno e controlado, criado apenas para o teste.

Isso mantém o teste rápido e independente do dataset real do
projeto (milhares de linhas), enquanto verifica de ponta a ponta
que um arquivo com duplicidades, valores ausentes/inconsistentes e
um rótulo de risco inválido é tratado sem lançar exceções para
casos recuperáveis.
"""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import _pathsetup  # noqa: F401

import pandas as pd

from validation import VALID_RISK_LEVELS, clean_dataframe

FEATURES = [
    "soil_moisture",
    "pitch",
    "roll",
    "water_distance",
    "precipitation_mm",
]

TARGET = "operational_risk"


class DatasetCleaningIntegrationTests(unittest.TestCase):

    def setUp(self):
        self._temporary_directory = TemporaryDirectory()
        self.addCleanup(self._temporary_directory.cleanup)

        self._csv_path = Path(self._temporary_directory.name) / "dataset.csv"

        rows = [
            # Linha válida.
            {
                "soil_moisture": 40.0, "pitch": 3.0, "roll": -1.0,
                "water_distance": 200.0, "precipitation_mm": 5.0,
                "operational_risk": "LOW",
            },
            # Duplicata exata da linha anterior.
            {
                "soil_moisture": 40.0, "pitch": 3.0, "roll": -1.0,
                "water_distance": 200.0, "precipitation_mm": 5.0,
                "operational_risk": "LOW",
            },
            # Valor fora do intervalo plausível (será ajustado).
            {
                "soil_moisture": 250.0, "pitch": 4.0, "roll": 1.0,
                "water_distance": 150.0, "precipitation_mm": 12.0,
                "operational_risk": "MEDIUM",
            },
            # Valor não numérico em uma feature (vira ausente).
            {
                "soil_moisture": "erro_sensor", "pitch": 2.0, "roll": 0.5,
                "water_distance": 300.0, "precipitation_mm": 8.0,
                "operational_risk": "LOW",
            },
            # Rótulo de risco inválido - descartada pelo filtro de
            # target, assim como em src/model.py.
            {
                "soil_moisture": 60.0, "pitch": 6.0, "roll": 2.0,
                "water_distance": 90.0, "precipitation_mm": 20.0,
                "operational_risk": "SEVERO",
            },
        ]

        pd.DataFrame(rows).to_csv(self._csv_path, index=False)

    def test_full_cleaning_pipeline_matches_model_py_behaviour(self):
        # Único teste do arquivo, de propósito: aqui o valor está em
        # rodar a limpeza real sobre UM dataset que combina, ao mesmo
        # tempo, uma duplicata, um valor fora de faixa, um valor não
        # numérico e um rótulo de risco inválido - exatamente a
        # combinação de problemas que src/model.py precisa suportar em
        # um dataset real. Dividir isso em vários testes menores
        # obrigaria a recriar o mesmo CSV várias vezes sem ganhar
        # clareza adicional.

        dataframe = pd.read_csv(self._csv_path)
        self.assertEqual(len(dataframe), 5)

        cleaned, report = clean_dataframe(
            dataframe,
            numeric_columns=FEATURES,
            required_columns=FEATURES + [TARGET],
        )

        # Mesma etapa aplicada em src/model.py: descarta linhas cujo
        # rótulo não pertence ao conjunto de riscos válidos.
        invalid_target_mask = ~cleaned[TARGET].isin(VALID_RISK_LEVELS)
        cleaned = cleaned.loc[~invalid_target_mask].reset_index(drop=True)

        # 5 linhas de entrada - 1 duplicata - 1 rótulo inválido = 3.
        self.assertEqual(len(cleaned), 3)

        self.assertEqual(report["duplicates_removed"], 1)
        self.assertEqual(
            report["out_of_range_clipped"].get("soil_moisture"), 1
        )
        self.assertEqual(
            report["non_numeric_coerced"].get("soil_moisture"), 1
        )

        # Nenhum valor de feature (entre os presentes - a linha com
        # "erro_sensor" permanece com soil_moisture ausente, a ser
        # tratado pelo SimpleImputer do pipeline de ML) deve
        # ultrapassar os limites plausíveis após a limpeza.
        present_values = cleaned["soil_moisture"].dropna()
        self.assertTrue((present_values <= 100.0).all())
        self.assertTrue((present_values >= 0.0).all())
        self.assertEqual(cleaned["soil_moisture"].isna().sum(), 1)

        # Todos os rótulos restantes pertencem ao conjunto esperado.
        self.assertTrue(cleaned[TARGET].isin(VALID_RISK_LEVELS).all())


if __name__ == "__main__":
    unittest.main()
