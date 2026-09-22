"""
Testes unitários para src/risk/risk_service.py.

Cobrem a classificação de precipitação, a combinação de níveis de
risco (get_highest_risk) e as regras de composição do risco
operacional final - inclusive as regras combinatórias (precipitação
alta + outro fator alto) que produzem CRITICAL mesmo sem nenhum
fator individual nesse nível, e a regra de contagem de fatores
MEDIUM simultâneos.

Onde a mesma função é testada várias vezes só variando o valor de
entrada e o resultado esperado, os casos são agrupados em um único
teste usando ``subTest`` - isso evita ter vários métodos de teste
fazendo, na prática, a mesma verificação em etapas separadas, sem
perder a granularidade: se um dos casos falhar, o relatório do
unittest continua indicando exatamente qual ``subTest`` quebrou.
"""

import unittest

import _pathsetup  # noqa: F401

from risk.risk_service import (
    RISK_CRITICAL,
    RISK_HIGH,
    RISK_LOW,
    RISK_MEDIUM,
    evaluate_operational_risk,
    evaluate_precipitation_risk,
    get_highest_risk,
)


class EvaluatePrecipitationRiskTests(unittest.TestCase):
    """Classificação de risco a partir da precipitação acumulada."""

    def test_precipitation_thresholds(self):
        # evaluate_precipitation_risk deve mapear a precipitação (mm)
        # para LOW/MEDIUM/HIGH/CRITICAL de acordo com os limiares
        # definidos em risk_service.py. Testamos os dois extremos de
        # cada faixa (o maior valor ainda aceito e o menor valor que
        # já pertence à próxima faixa) para garantir que os limites
        # (<=, >) estão implementados corretamente.

        cases = [
            (0.0, RISK_LOW),
            (15.0, RISK_LOW),         # limite superior da faixa LOW
            (15.1, RISK_MEDIUM),      # primeiro valor da faixa MEDIUM
            (30.0, RISK_MEDIUM),      # limite superior da faixa MEDIUM
            (30.1, RISK_HIGH),        # primeiro valor da faixa HIGH
            (45.0, RISK_HIGH),        # limite superior da faixa HIGH
            (45.1, RISK_CRITICAL),    # primeiro valor da faixa CRITICAL
            (1000.0, RISK_CRITICAL),
        ]

        for precipitation_mm, expected_risk in cases:
            with self.subTest(precipitation_mm=precipitation_mm):
                self.assertEqual(
                    evaluate_precipitation_risk(precipitation_mm),
                    expected_risk,
                )


class GetHighestRiskTests(unittest.TestCase):
    """Seleção do nível de risco mais severo entre vários valores."""

    def test_returns_the_most_severe_level_in_each_scenario(self):
        # get_highest_risk deve retornar o valor de maior severidade
        # recebido, cobrindo três formatos de entrada: vários níveis
        # diferentes, um único valor e vários valores iguais (empate).

        cases = [
            ((RISK_LOW, RISK_MEDIUM, RISK_HIGH), RISK_HIGH),
            ((RISK_CRITICAL,), RISK_CRITICAL),
            ((RISK_LOW, RISK_LOW), RISK_LOW),
        ]

        for risks, expected_risk in cases:
            with self.subTest(risks=risks):
                self.assertEqual(get_highest_risk(*risks), expected_risk)


class EvaluateOperationalRiskTests(unittest.TestCase):
    """
    Composição do risco operacional final, a regra mais complexa do
    projeto: combina o risco já calculado pelo ESP32
    (sensor_operational_risk) com a precipitação e com os fatores
    individuais (solo, pitch, roll, água).
    """

    def _evaluate(self, **overrides):
        """Cenário base 100% LOW, com os campos informados sobrescritos."""

        base = {
            "sensor_operational_risk": RISK_LOW,
            "precipitation_risk": RISK_LOW,
            "soil_risk": RISK_LOW,
            "pitch_risk": RISK_LOW,
            "roll_risk": RISK_LOW,
            "water_risk": RISK_LOW,
        }
        base.update(overrides)
        return evaluate_operational_risk(**base)

    def test_all_low_stays_low(self):
        # Caso base: quando nenhum fator indica risco, o resultado
        # final também deve ser LOW. Serve de referência para as
        # demais regras, que partem sempre deste cenário e alteram
        # apenas o(s) fator(es) sob teste.

        self.assertEqual(self._evaluate(), RISK_LOW)

    def test_any_critical_input_is_critical(self):
        # Regra de maior prioridade: se o ESP32 OU a precipitação já
        # indicam CRITICAL, o risco final é CRITICAL imediatamente,
        # sem depender de nenhuma outra combinação.

        self.assertEqual(
            self._evaluate(sensor_operational_risk=RISK_CRITICAL),
            RISK_CRITICAL,
        )
        self.assertEqual(
            self._evaluate(precipitation_risk=RISK_CRITICAL),
            RISK_CRITICAL,
        )

    def test_high_precipitation_combined_with_another_high_factor_is_critical(self):
        # Regra combinatória central do risco operacional: precipitação
        # HIGH junto de QUALQUER outro fator também HIGH (solo,
        # inclinação longitudinal, inclinação lateral ou proximidade da
        # água) deve escalar o resultado para CRITICAL, mesmo que
        # nenhum fator isolado seja CRITICAL. Os quatro fatores usam a
        # mesma regra no código-fonte, por isso são testados em um
        # único laço em vez de quatro métodos separados.

        risk_fields = ["soil_risk", "pitch_risk", "roll_risk", "water_risk"]

        for field_name in risk_fields:
            with self.subTest(field_name=field_name):
                self.assertEqual(
                    self._evaluate(
                        precipitation_risk=RISK_HIGH,
                        **{field_name: RISK_HIGH},
                    ),
                    RISK_CRITICAL,
                )

    def test_medium_factor_count_threshold(self):
        # Regra de contagem: dois ou mais fatores em MEDIUM ao mesmo
        # tempo escalam o resultado para HIGH, mas um único fator
        # MEDIUM isolado (fora do risco já consolidado pelo ESP32 ou da
        # precipitação) não é suficiente. Os dois lados dessa fronteira
        # (1 fator vs. 2 fatores) são o mesmo teste de limite, por isso
        # ficam juntos em um só método.

        self.assertEqual(
            self._evaluate(soil_risk=RISK_MEDIUM),
            RISK_LOW,
        )
        self.assertEqual(
            self._evaluate(soil_risk=RISK_MEDIUM, pitch_risk=RISK_MEDIUM),
            RISK_HIGH,
        )

    def test_fallback_picks_the_highest_between_sensor_and_precipitation_risk(self):
        # Quando nenhuma regra combinatória é acionada, o resultado cai
        # no fallback get_highest_risk(sensor_operational_risk,
        # precipitation_risk). Testamos os dois lados dessa comparação
        # vencendo (uma vez a precipitação, outra vez o risco já
        # consolidado pelo ESP32) para garantir que o fallback não
        # favorece sempre o mesmo lado.

        self.assertEqual(
            self._evaluate(precipitation_risk=RISK_MEDIUM),
            RISK_MEDIUM,
        )
        self.assertEqual(
            self._evaluate(sensor_operational_risk=RISK_HIGH),
            RISK_HIGH,
        )


if __name__ == "__main__":
    unittest.main()
