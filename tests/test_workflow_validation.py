"""
Testes unitários para as checagens de pré-requisito do menu,
adicionadas em src/validation.py na Sprint 4
(ensure_dataset_ready / ensure_model_ready / ensure_database_ready).

Estas funções não validam o *conteúdo* de um dado (isso já é
coberto por test_validation.py): elas garantem que uma opção do
menu só seja executada depois que o seu pré-requisito (dataset
gerado, modelo treinado, banco de dados preparado) já existe,
levantando WorkflowOrderError com uma mensagem que indica qual
opção do menu resolve o problema - em vez de deixar a aplicação
falhar mais adiante com um erro técnico (FileNotFoundError,
sqlite3.OperationalError, etc.), o que é exatamente o cenário que
o usuário descreveu: "usar uma função do menu antes de outra que
precisa ser feita antes".
"""

import sqlite3
import tempfile
import unittest
from pathlib import Path

import _pathsetup  # noqa: F401

from exceptions import WorkflowOrderError
from validation import (
    ensure_database_ready,
    ensure_dataset_ready,
    ensure_file_exists,
    ensure_model_ready,
)


class EnsureFileExistsTests(unittest.TestCase):
    """Comportamento genérico compartilhado pelas checagens específicas."""

    def test_missing_file_raises_workflow_order_error(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            missing_path = Path(tmp_dir) / "nao_existe.csv"

            with self.assertRaises(WorkflowOrderError) as context:
                ensure_file_exists(
                    missing_path,
                    what="O arquivo X",
                    how_to_fix="Execute a opção 'Y' do menu.",
                )

            # A mensagem deve orientar o usuário sobre como resolver,
            # não apenas informar que algo deu errado.
            self.assertIn("Execute a opção 'Y' do menu.", str(context.exception))

    def test_existing_file_does_not_raise(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            existing_path = Path(tmp_dir) / "existe.csv"
            existing_path.write_text("conteudo", encoding="utf-8")

            try:
                ensure_file_exists(
                    existing_path,
                    what="O arquivo X",
                    how_to_fix="Execute a opção 'Y' do menu.",
                )
            except WorkflowOrderError:
                self.fail(
                    "ensure_file_exists não deveria levantar erro "
                    "para um arquivo existente."
                )

    def test_directory_is_not_accepted_as_a_file(self):
        # Um diretório com o mesmo nome do arquivo esperado não deve
        # ser aceito como se o pré-requisito tivesse sido cumprido.
        with tempfile.TemporaryDirectory() as tmp_dir:
            directory_path = Path(tmp_dir) / "pasta"
            directory_path.mkdir()

            with self.assertRaises(WorkflowOrderError):
                ensure_file_exists(
                    directory_path,
                    what="O arquivo X",
                    how_to_fix="Execute a opção 'Y' do menu.",
                )


class EnsureDatasetAndModelReadyTests(unittest.TestCase):

    def test_ensure_dataset_ready_mentions_generate_dataset_option(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            missing_dataset = Path(tmp_dir) / "dataset_agroguardian.csv"

            with self.assertRaises(WorkflowOrderError) as context:
                ensure_dataset_ready(missing_dataset)

            self.assertIn("2 - Gerar Dataset", str(context.exception))

    def test_ensure_model_ready_mentions_train_model_option(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            missing_model = Path(tmp_dir) / "operational_risk_model.joblib"

            with self.assertRaises(WorkflowOrderError) as context:
                ensure_model_ready(missing_model)

            self.assertIn("3 - Treinar Modelo", str(context.exception))


class EnsureDatabaseReadyTests(unittest.TestCase):
    """
    ensure_database_ready faz uma checagem em duas etapas: primeiro
    a existência do arquivo, depois a existência da tabela
    'sensor_readings' dentro dele - um banco vazio não é suficiente.
    """

    def test_missing_database_file_raises_workflow_order_error(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            missing_db = Path(tmp_dir) / "agroguardian.db"

            with self.assertRaises(WorkflowOrderError) as context:
                ensure_database_ready(missing_db)

            self.assertIn(
                "4 - Preparar Banco de Dados", str(context.exception)
            )

    def test_database_without_expected_table_raises_workflow_order_error(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = Path(tmp_dir) / "agroguardian.db"

            # Banco existe, mas nunca passou por database_setup.py:
            # nenhuma tabela foi criada.
            connection = sqlite3.connect(db_path)
            connection.close()

            with self.assertRaises(WorkflowOrderError) as context:
                ensure_database_ready(db_path)

            self.assertIn(
                "4 - Preparar Banco de Dados", str(context.exception)
            )

    def test_database_with_expected_table_does_not_raise(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = Path(tmp_dir) / "agroguardian.db"

            connection = sqlite3.connect(db_path)
            connection.execute(
                "CREATE TABLE sensor_readings (id INTEGER PRIMARY KEY)"
            )
            connection.commit()
            connection.close()

            try:
                ensure_database_ready(db_path)
            except WorkflowOrderError:
                self.fail(
                    "ensure_database_ready não deveria levantar erro "
                    "quando a tabela sensor_readings já existe."
                )


if __name__ == "__main__":
    unittest.main()