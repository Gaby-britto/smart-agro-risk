"""
Testes unitários para src/config.py.

Cobrem os três utilitários de leitura de variáveis de ambiente
(get_str/get_float/get_int, usados para customizar o banco de
dados, a API climática e a comunicação Serial sem alterar código -
ver .env.example) e confirmam que os valores padrão expostos pelo
módulo têm o tipo correto.

As três funções get_str/get_float/get_int compartilham exatamente a
mesma lógica (variável não definida -> default; variável válida ->
valor convertido; variável inválida -> default), então, em vez de
repetir três métodos de teste quase idênticos para cada uma, cada
função ganha um único teste com os três cenários agrupados via
subTest.
"""

import os
import unittest
from pathlib import Path

import _pathsetup  # noqa: F401

import config


class GetStrTests(unittest.TestCase):

    def test_unset_and_set_and_empty_environment_variable(self):
        # get_str deve: (1) devolver o valor padrão quando a variável
        # não existe; (2) devolver o valor da variável quando ela está
        # definida; (3) tratar uma variável definida como string vazia
        # da mesma forma que uma variável ausente (cai no padrão) - um
        # ".env" com uma linha em branco não deve virar um valor
        # vazio inesperado em produção.

        self.assertEqual(
            config.get_str("AGROGUARDIAN_TEST_UNSET_VAR", "padrao"),
            "padrao",
        )

        os.environ["AGROGUARDIAN_TEST_STR_VAR"] = "customizado"
        try:
            self.assertEqual(
                config.get_str("AGROGUARDIAN_TEST_STR_VAR", "padrao"),
                "customizado",
            )
        finally:
            del os.environ["AGROGUARDIAN_TEST_STR_VAR"]

        os.environ["AGROGUARDIAN_TEST_EMPTY_VAR"] = ""
        try:
            self.assertEqual(
                config.get_str("AGROGUARDIAN_TEST_EMPTY_VAR", "padrao"),
                "padrao",
            )
        finally:
            del os.environ["AGROGUARDIAN_TEST_EMPTY_VAR"]


class GetFloatTests(unittest.TestCase):

    def test_unset_valid_and_invalid_environment_variable(self):
        # get_float deve: (1) devolver o valor padrão quando a
        # variável não existe; (2) converter corretamente uma variável
        # numérica válida; (3) cair no valor padrão quando a variável
        # existe mas não pode ser convertida para float, em vez de
        # propagar um ValueError e derrubar a inicialização da
        # aplicação.

        self.assertEqual(
            config.get_float("AGROGUARDIAN_TEST_UNSET_FLOAT", -23.5),
            -23.5,
        )

        os.environ["AGROGUARDIAN_TEST_FLOAT_VAR"] = "12.34"
        try:
            self.assertEqual(
                config.get_float("AGROGUARDIAN_TEST_FLOAT_VAR", 0.0),
                12.34,
            )
        finally:
            del os.environ["AGROGUARDIAN_TEST_FLOAT_VAR"]

        os.environ["AGROGUARDIAN_TEST_BAD_FLOAT_VAR"] = "não é número"
        try:
            self.assertEqual(
                config.get_float("AGROGUARDIAN_TEST_BAD_FLOAT_VAR", 7.0),
                7.0,
            )
        finally:
            del os.environ["AGROGUARDIAN_TEST_BAD_FLOAT_VAR"]


class GetIntTests(unittest.TestCase):

    def test_unset_valid_and_invalid_environment_variable(self):
        # Mesmo comportamento de GetFloatTests, mas para get_int
        # (usada, por exemplo, para AGROGUARDIAN_SERIAL_BAUD_RATE).

        self.assertEqual(
            config.get_int("AGROGUARDIAN_TEST_UNSET_INT", 115200),
            115200,
        )

        os.environ["AGROGUARDIAN_TEST_INT_VAR"] = "9600"
        try:
            self.assertEqual(
                config.get_int("AGROGUARDIAN_TEST_INT_VAR", 0),
                9600,
            )
        finally:
            del os.environ["AGROGUARDIAN_TEST_INT_VAR"]

        os.environ["AGROGUARDIAN_TEST_BAD_INT_VAR"] = "abc"
        try:
            self.assertEqual(
                config.get_int("AGROGUARDIAN_TEST_BAD_INT_VAR", 5),
                5,
            )
        finally:
            del os.environ["AGROGUARDIAN_TEST_BAD_INT_VAR"]


class ConfigValueTypesTests(unittest.TestCase):

    def test_exposed_config_values_have_the_expected_types(self):
        # Verifica apenas o *tipo* dos valores expostos pelo módulo
        # (DATABASE_PATH, coordenadas climáticas e parâmetros da
        # Serial), sem assumir um conteúdo fixo: caso a máquina de quem
        # executa os testes já possua um arquivo .env customizado (o
        # que é esperado e incentivado - ver .env.example), os valores
        # reais podem ser diferentes dos padrões de fábrica, e isso não
        # deve ser tratado como uma falha de teste.

        self.assertIsInstance(config.DATABASE_PATH, Path)
        self.assertTrue(str(config.DATABASE_PATH).endswith(".db"))

        self.assertIsInstance(config.WEATHER_LATITUDE, float)
        self.assertIsInstance(config.WEATHER_LONGITUDE, float)

        self.assertIsInstance(config.SERIAL_URL, str)
        self.assertIsInstance(config.SERIAL_BAUD_RATE, int)
        self.assertIsInstance(config.SERIAL_TIMEOUT, int)


if __name__ == "__main__":
    unittest.main()
