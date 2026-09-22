"""
Testes unitários para src/sensors/serial_sensor_reader.py.

Focam na função pura ``parse_line``, responsável por interpretar as
mensagens enviadas pelo ESP32 via Serial. Nenhuma conexão Serial
real é aberta nestes testes.

Cobrem especificamente a correção aplicada na Sprint 4: ``float()``
aceita silenciosamente os literais "nan" e "inf"/"-inf", o que antes
permitia que uma leitura corrompida do sensor se propagasse pelo
sistema (e quebrasse, por exemplo, as comparações numéricas das
regras de risco). Agora essas leituras são descartadas, junto com
qualquer outro valor numérico inválido.
"""

import unittest

import _pathsetup  # noqa: F401

from sensors.serial_sensor_reader import parse_line

VALID_LINE = (
    "soil_moisture=62.4;"
    "pitch=13.7;"
    "roll=2.8;"
    "water_distance=185.3;"
    "soil_risk=MEDIUM;"
    "pitch_risk=HIGH;"
    "roll_risk=LOW;"
    "water_risk=LOW;"
    "sensor_operational_risk=HIGH;"
)


class ParseLineTests(unittest.TestCase):

    def test_valid_line_is_parsed_completely(self):
        # Caminho feliz: uma linha completa e bem formada deve ser
        # convertida em um dicionário com os valores numéricos como
        # float e os campos de risco como string, servindo de
        # referência para os demais testes (que partem desta mesma
        # linha e quebram um único aspecto por vez).

        result = parse_line(VALID_LINE)

        self.assertIsNotNone(result)
        self.assertEqual(result["soil_moisture"], 62.4)
        self.assertEqual(result["soil_risk"], "MEDIUM")
        self.assertEqual(result["sensor_operational_risk"], "HIGH")

    def test_missing_required_field_returns_none(self):
        # Se qualquer campo obrigatório (sensor ou risco) não vier na
        # mensagem, a leitura inteira deve ser descartada (None) - o
        # sistema aguarda o próximo ciclo em vez de trabalhar com um
        # snapshot incompleto.

        line = VALID_LINE.replace("water_distance=185.3;", "")
        self.assertIsNone(parse_line(line))

    def test_invalid_numeric_values_are_rejected(self):
        # Qualquer valor que não represente um número de sensor
        # confiável deve descartar a leitura inteira: texto não
        # numérico (erro de leitura), e os casos especiais "nan" e
        # "inf"/"-inf" - que Python aceita como float válido, mas que
        # na prática indicam uma leitura corrompida do sensor. Os
        # quatro casos exercitam o mesmo comportamento de descarte, por
        # isso ficam agrupados em um único teste.

        invalid_values = ["abc", "nan", "inf", "-inf"]

        for invalid_value in invalid_values:
            with self.subTest(invalid_value=invalid_value):
                line = VALID_LINE.replace("pitch=13.7", f"pitch={invalid_value}")
                self.assertIsNone(parse_line(line))

    def test_empty_line_returns_none(self):
        # Um ciclo de leitura sem nenhum conteúdo (linha vazia) é
        # diferente de uma linha malformada: também deve resultar em
        # None, sem tentar interpretar nada.

        self.assertIsNone(parse_line(""))

    def test_extraneous_or_malformed_tokens_are_ignored(self):
        # Um campo que o sistema não conhece (chave fora de
        # SENSOR_FIELDS/RISK_FIELDS) ou um trecho sem o separador "="
        # não devem impedir a leitura dos demais campos válidos -
        # ambos os casos testam a mesma tolerância do parser a "ruído"
        # na mensagem, então ficam no mesmo teste.

        line_with_unknown_field = VALID_LINE + "unexpected_field=123;"
        result = parse_line(line_with_unknown_field)
        self.assertIsNotNone(result)
        self.assertNotIn("unexpected_field", result)

        line_with_malformed_token = VALID_LINE + "garbage_without_separator;"
        result = parse_line(line_with_malformed_token)
        self.assertIsNotNone(result)


if __name__ == "__main__":
    unittest.main()
