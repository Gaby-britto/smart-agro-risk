"""
Testes unitários para src/logger.py.

Cobrem as duas capacidades adicionadas na Sprint 4 para reforçar a
rastreabilidade do sistema:

- ``log_event``, usada por todo o fluxo (menu, previsão, persistência)
  para registrar entradas, saídas e decisões em um formato único e
  pesquisável;
- ``read_recent_log_lines``, usada pelo menu ("6 - Visualizar logs")
  e pelo dashboard para exibir o próprio arquivo de log ao usuário.

Não testamos a configuração de rotação do RotatingFileHandler em si
(é uma responsabilidade da biblioteca padrão do Python, não uma
regra de negócio do projeto); o foco é o comportamento que a
aplicação realmente depende.
"""

import logging
import unittest

import _pathsetup  # noqa: F401

from logger import get_logger, log_event, read_recent_log_lines


class GetLoggerTests(unittest.TestCase):

    def test_get_logger_returns_the_same_singleton_instance(self):
        # main.py, menu.py, validation.py, etc. chamam get_logger()
        # de forma independente e esperam terminar todos escrevendo
        # no mesmo arquivo - por isso deve ser sempre a mesma
        # instância, sem duplicar handlers a cada chamada.
        first_call = get_logger()
        second_call = get_logger()

        self.assertIs(first_call, second_call)
        self.assertEqual(len(first_call.handlers), len(second_call.handlers))

    def test_logger_has_a_file_handler_and_a_console_handler(self):
        application_logger = get_logger()

        handler_types = [type(handler) for handler in application_logger.handlers]

        self.assertTrue(
            any(
                issubclass(handler_type, logging.FileHandler)
                for handler_type in handler_types
            ),
            "Esperado ao menos um handler de arquivo (rotação em disco).",
        )

        self.assertTrue(
            any(
                handler_type is logging.StreamHandler
                for handler_type in handler_types
            ),
            "Esperado um handler de console para alertas WARNING+.",
        )


class LogEventTests(unittest.TestCase):
    """
    log_event delega para logger.info/warning/error de acordo com o
    status informado, e formata a mensagem em um padrão único
    ([ação] status=... | chave=valor, ...).
    """

    def setUp(self):
        self.records = []

        class _CollectingHandler(logging.Handler):
            def emit(inner_self, record):  # noqa: N805 - assinatura do logging
                self.records.append(record)

        self.collecting_handler = _CollectingHandler()
        self.test_logger = logging.getLogger("AgroGuardianTest.log_event")
        self.test_logger.setLevel(logging.DEBUG)
        self.test_logger.addHandler(self.collecting_handler)
        self.test_logger.propagate = False

    def tearDown(self):
        self.test_logger.removeHandler(self.collecting_handler)

    def test_ok_status_logs_at_info_level_with_details_in_message(self):
        log_event(
            "previsao_ml",
            status="OK",
            logger=self.test_logger,
            predicted_risk="HIGH",
            predictive_risk_score=72.5,
        )

        self.assertEqual(len(self.records), 1)
        record = self.records[0]

        self.assertEqual(record.levelno, logging.INFO)
        self.assertIn("[previsao_ml]", record.getMessage())
        self.assertIn("status=OK", record.getMessage())
        self.assertIn("predicted_risk=HIGH", record.getMessage())
        self.assertIn("predictive_risk_score=72.5", record.getMessage())

    def test_rejected_status_logs_at_warning_level(self):
        log_event(
            "menu_opcao",
            status="REJEITADO",
            logger=self.test_logger,
            motivo="modelo ainda não treinado",
        )

        self.assertEqual(self.records[0].levelno, logging.WARNING)

    def test_error_status_logs_at_error_level(self):
        log_event(
            "acesso_banco",
            status="ERRO",
            logger=self.test_logger,
            motivo="tabela ausente",
        )

        self.assertEqual(self.records[0].levelno, logging.ERROR)

    def test_missing_details_still_produce_a_valid_message(self):
        # Um evento sem detalhes adicionais (por exemplo, apenas
        # sinalizando que uma etapa começou) não deve quebrar a
        # formatação da mensagem.
        log_event("leitura_sensor", status="INICIADO", logger=self.test_logger)

        self.assertIn("[leitura_sensor]", self.records[0].getMessage())
        self.assertIn("status=INICIADO", self.records[0].getMessage())


class ReadRecentLogLinesTests(unittest.TestCase):

    def test_read_recent_log_lines_returns_a_list_of_strings(self):
        # Garante que a leitura seja feita a partir do arquivo real
        # de log da aplicação (logs/app.log), usado pelo menu e pelo
        # dashboard, e que o resultado seja utilizável diretamente
        # (uma lista de linhas de texto, sem quebras de linha).
        get_logger().info("Linha de teste para test_logger.py")

        lines = read_recent_log_lines(limit=5)

        self.assertIsInstance(lines, list)
        self.assertLessEqual(len(lines), 5)

        for line in lines:
            self.assertIsInstance(line, str)
            self.assertNotIn("\n", line)

    def test_limit_is_respected(self):
        logger_instance = get_logger()

        for index in range(10):
            logger_instance.info(f"Linha de teste numero {index}")

        lines = read_recent_log_lines(limit=3)

        self.assertEqual(len(lines), 3)


if __name__ == "__main__":
    unittest.main()