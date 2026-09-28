# ==========================================================
# AgroGuardian AI - Validação e limpeza de dados
# ==========================================================

"""
Camada de validação e limpeza de dados do AgroGuardian AI.

Centraliza as regras utilizadas para:

- garantir que os valores numéricos recebidos dos sensores, da API
  climática ou de arquivos externos estejam dentro de limites
  fisicamente plausíveis;
- padronizar o tratamento de valores ausentes, duplicados e
  inconsistentes antes que os dados alimentem o modelo de Machine
  Learning ou sejam persistidos no banco de dados;
- impedir que uma leitura corrompida derrube a aplicação,
  substituindo falhas silenciosas ou tracebacks genéricos por
  mensagens claras e por um registro no log (ver logger.py).

Este módulo é utilizado por:

- ``database/sensor_repository.py``, antes de persistir um
  snapshot operacional;
- ``src/model.py``, antes do treinamento do modelo;
- ``src/ml/prediction_service.py``, antes de previsões em lote
  (upload de CSV pelo dashboard).
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Iterable

import pandas as pd

from exceptions import DataValidationError, WorkflowOrderError
from logger import get_logger

logger = get_logger()


# ==========================================================
# Valores de risco válidos
# ==========================================================

# Qualquer campo de risco calculado pelas regras determinísticas,
# pelo ESP32 ou pelo modelo de Machine Learning deve pertencer a
# este conjunto. Um valor fora dele indica dado corrompido ou
# incompatibilidade de versão entre os componentes do sistema.
VALID_RISK_LEVELS = frozenset({"LOW", "MEDIUM", "HIGH", "CRITICAL"})

# Campos que representam uma classificação de risco (texto).
RISK_FIELDS = (
    "soil_risk",
    "pitch_risk",
    "roll_risk",
    "water_risk",
    "precipitation_risk",
    "sensor_operational_risk",
    "operational_risk",
    "predicted_risk",
)

# ==========================================================
# Limites fisicamente plausíveis das variáveis primárias
# ==========================================================

# Utilizados tanto para leituras individuais (ESP32) quanto para
# arquivos em lote (dataset de treino ou upload no dashboard).
#
# Um valor fora desses limites não significa necessariamente um
# erro de programação: pode ser ruído do sensor, uma falha pontual
# de leitura ou um registro digitado manualmente de forma
# incorreta. Por isso ele não derruba a aplicação: é ajustado
# (clipado) para o limite mais próximo e o ocorrido é registrado
# no log para auditoria.
NUMERIC_FIELD_RANGES: dict[str, tuple[float, float]] = {
    "soil_moisture": (0.0, 100.0),        # % de umidade do solo
    "pitch": (-90.0, 90.0),                # graus
    "roll": (-90.0, 90.0),                 # graus
    "water_distance": (0.0, 2000.0),       # metros
    "precipitation_mm": (0.0, 500.0),      # milímetros acumulados
}


# ==========================================================
# Validação de valores individuais
# ==========================================================

def validate_risk_label(field_name: str, value: str) -> str:
    """
    Garante que um campo de risco contenha um valor conhecido.

    Levanta ``DataValidationError`` caso contrário, pois não existe
    uma forma segura de "corrigir" uma classificação de risco
    desconhecida - ao contrário de um valor numérico fora de
    intervalo, que pode ser ajustado aos limites esperados.
    """

    if not isinstance(value, str) or value.upper() not in VALID_RISK_LEVELS:
        raise DataValidationError(
            f"Valor de risco inválido para '{field_name}': {value!r}. "
            f"Esperado um dos seguintes: {sorted(VALID_RISK_LEVELS)}."
        )

    return value.upper()


def clamp_numeric_field(
    field_name: str,
    value,
    *,
    ranges: dict[str, tuple[float, float]] | None = None,
) -> float:
    """
    Converte e valida um único valor numérico de sensor.

    - valores não numéricos (None, texto inválido) levantam
      ``DataValidationError``, pois representam uma falha
      estrutural na leitura;
    - valores NaN/infinitos são tratados da mesma forma, já que
      indicam corrupção do dado (por exemplo, ``float("nan")``
      seria aceito silenciosamente por um simples ``float(valor)``);
    - valores numéricos fora do intervalo fisicamente plausível são
      ajustados (clipados) ao limite mais próximo, e o ocorrido é
      registrado no log - a leitura continua sendo processada em
      vez de interromper o fluxo da aplicação.
    """

    ranges = NUMERIC_FIELD_RANGES if ranges is None else ranges

    try:
        numeric_value = float(value)
    except (TypeError, ValueError) as error:
        raise DataValidationError(
            f"Valor não numérico recebido para '{field_name}': {value!r}."
        ) from error

    if not math.isfinite(numeric_value):
        raise DataValidationError(
            f"Valor inválido (NaN/infinito) recebido para '{field_name}': "
            f"{value!r}."
        )

    bounds = ranges.get(field_name)

    if bounds is not None:
        lower, upper = bounds

        if numeric_value < lower or numeric_value > upper:
            clamped_value = min(max(numeric_value, lower), upper)

            logger.warning(
                "Valor fora do intervalo esperado para '%s': %s "
                "(esperado entre %s e %s). Ajustado para %s.",
                field_name,
                numeric_value,
                lower,
                upper,
                clamped_value,
            )

            return clamped_value

    return numeric_value


def validate_sensor_reading(readings: dict) -> dict:
    """
    Valida e normaliza um snapshot operacional completo antes de
    ele ser persistido no banco de dados.

    Retorna uma cópia do dicionário original com os valores
    numéricos ajustados aos limites plausíveis e os campos de risco
    normalizados em maiúsculas. Não modifica o dicionário recebido.
    """

    sanitized = dict(readings)

    for field_name in NUMERIC_FIELD_RANGES:
        if field_name in sanitized:
            sanitized[field_name] = clamp_numeric_field(
                field_name,
                sanitized[field_name],
            )

    for field_name in RISK_FIELDS:
        if field_name in sanitized:
            sanitized[field_name] = validate_risk_label(
                field_name,
                sanitized[field_name],
            )

    return sanitized


# ==========================================================
# Limpeza de DataFrames (dataset de treino / upload em lote)
# ==========================================================

def clean_dataframe(
    dataframe: pd.DataFrame,
    *,
    numeric_columns: Iterable[str],
    required_columns: Iterable[str] | None = None,
    ranges: dict[str, tuple[float, float]] | None = None,
    drop_rows_missing_all: bool = True,
) -> tuple[pd.DataFrame, dict]:
    """
    Limpa um DataFrame antes do treinamento do modelo ou de uma
    previsão em lote, tratando duplicidades, valores ausentes e
    dados inconsistentes.

    Etapas realizadas:

    1. valida se todas as colunas obrigatórias estão presentes;
    2. remove linhas totalmente duplicadas;
    3. converte cada coluna numérica com ``pd.to_numeric`` -
       valores que não podem ser convertidos (texto inválido, por
       exemplo) tornam-se ausentes (NaN) em vez de quebrar o
       processamento; o pipeline de Machine Learning já trata
       valores ausentes através de um ``SimpleImputer``;
    4. ajusta (clipa) valores numéricos fora do intervalo
       fisicamente plausível definido em ``NUMERIC_FIELD_RANGES``;
    5. descarta linhas cujas colunas numéricas obrigatórias estejam
       *todas* ausentes, pois não há nenhuma informação real para
       processar (a imputação por mediana apenas mascararia uma
       linha totalmente vazia).

    Retorna uma tupla ``(dataframe_limpo, relatorio)``, em que
    ``relatorio`` resume as ações realizadas e pode ser exibido no
    menu, no dashboard ou registrado no log para rastreabilidade.
    """

    ranges = NUMERIC_FIELD_RANGES if ranges is None else ranges
    numeric_columns = list(numeric_columns)
    required_columns = list(required_columns) if required_columns is not None else list(numeric_columns)

    report: dict = {
        "rows_in": int(len(dataframe)),
        "missing_columns": [],
        "duplicates_removed": 0,
        "non_numeric_coerced": {},
        "out_of_range_clipped": {},
        "rows_dropped_all_missing": 0,
        "rows_out": 0,
    }

    missing_columns = [
        column
        for column in required_columns
        if column not in dataframe.columns
    ]

    if missing_columns:
        report["missing_columns"] = missing_columns

        raise DataValidationError(
            "Dataset incompatível: colunas obrigatórias ausentes: "
            + ", ".join(missing_columns)
        )

    cleaned = dataframe.copy()

    # ------------------------------------------------------
    # Duplicidades
    # ------------------------------------------------------

    duplicate_mask = cleaned.duplicated()
    duplicates_found = int(duplicate_mask.sum())

    if duplicates_found:
        cleaned = cleaned.loc[~duplicate_mask].reset_index(drop=True)
        report["duplicates_removed"] = duplicates_found

        logger.warning(
            "%s linha(s) duplicada(s) removida(s) do dataset.",
            duplicates_found,
        )

    # ------------------------------------------------------
    # Coerção numérica e intervalos plausíveis
    # ------------------------------------------------------

    for column in numeric_columns:

        original_na_count = int(cleaned[column].isna().sum())
        coerced = pd.to_numeric(cleaned[column], errors="coerce")
        newly_invalid = int(coerced.isna().sum()) - original_na_count

        if newly_invalid > 0:
            report["non_numeric_coerced"][column] = newly_invalid

            logger.warning(
                "%s valor(es) não numérico(s) na coluna '%s' "
                "convertido(s) para ausente (NaN).",
                newly_invalid,
                column,
            )

        cleaned[column] = coerced

        bounds = ranges.get(column)

        if bounds is not None:
            lower, upper = bounds

            out_of_range_mask = cleaned[column].notna() & (
                (cleaned[column] < lower) | (cleaned[column] > upper)
            )

            out_of_range_count = int(out_of_range_mask.sum())

            if out_of_range_count:
                cleaned.loc[out_of_range_mask, column] = cleaned.loc[
                    out_of_range_mask, column
                ].clip(lower=lower, upper=upper)

                report["out_of_range_clipped"][column] = out_of_range_count

                logger.warning(
                    "%s valor(es) fora do intervalo esperado na coluna "
                    "'%s' foram ajustados para os limites (%s a %s).",
                    out_of_range_count,
                    column,
                    lower,
                    upper,
                )

    # ------------------------------------------------------
    # Linhas totalmente vazias
    # ------------------------------------------------------

    if drop_rows_missing_all and numeric_columns:
        all_missing_mask = cleaned[numeric_columns].isna().all(axis=1)
        dropped_count = int(all_missing_mask.sum())

        if dropped_count:
            cleaned = cleaned.loc[~all_missing_mask].reset_index(drop=True)
            report["rows_dropped_all_missing"] = dropped_count

            logger.warning(
                "%s linha(s) descartada(s) por não conter nenhum valor "
                "numérico válido nas colunas obrigatórias.",
                dropped_count,
            )

    report["rows_out"] = int(len(cleaned))

    return cleaned, report


def format_cleaning_report(report: dict) -> str:
    """
    Formata o relatório de limpeza retornado por
    ``clean_dataframe`` em um texto legível, para exibição no menu
    ou no dashboard.
    """

    lines = [
        f"Registros recebidos: {report['rows_in']}",
        f"Registros após limpeza: {report['rows_out']}",
    ]

    if report["duplicates_removed"]:
        lines.append(
            f"Duplicidades removidas: {report['duplicates_removed']}"
        )

    if report["non_numeric_coerced"]:
        for column, count in report["non_numeric_coerced"].items():
            lines.append(
                f"Valores não numéricos em '{column}': {count} "
                "(convertidos para ausente)"
            )

    if report["out_of_range_clipped"]:
        for column, count in report["out_of_range_clipped"].items():
            lines.append(
                f"Valores fora do intervalo em '{column}': {count} "
                "(ajustados aos limites)"
            )

    if report["rows_dropped_all_missing"]:
        lines.append(
            "Linhas descartadas (sem nenhum valor válido): "
            f"{report['rows_dropped_all_missing']}"
        )

    return "\n".join(lines)

    

# ==========================================================
# Validação de pré-requisitos do menu (ordem de execução)
# ==========================================================

"""
As funções abaixo respondem a um problema diferente das anteriores:
não se trata de validar o *conteúdo* de um dado, e sim de garantir
que uma opção do menu só seja executada depois que o seu
pré-requisito já foi cumprido - por exemplo, "Exibir leitura dos
sensores" (que usa o modelo treinado para prever o risco e grava o
resultado no banco) só faz sentido depois que "Treinar Modelo" e
"Preparar Banco de Dados" já foram executados ao menos uma vez.

Sem essa checagem, o usuário só descobriria o problema através de
um traceback técnico (``FileNotFoundError``, `sqlite3.OperationalError``
etc.) vindo de uma camada mais profunda da aplicação. Com ela, o
menu consegue interromper a operação de forma controlada, com uma
mensagem que já indica qual opção executar antes - sem derrubar a
aplicação.
"""


def ensure_file_exists(
    path: "str | Path",
    *,
    what: str,
    how_to_fix: str,
) -> None:
    """
    Garante que um arquivo (dataset, modelo, banco de dados, etc.)
    já foi gerado antes de uma etapa que depende dele.

    Levanta ``WorkflowOrderError`` com uma mensagem que descreve o
    que está faltando (``what``) e a opção do menu que resolve o
    problema (``how_to_fix``), em vez de deixar a aplicação falhar
    mais adiante com um erro técnico.
    """

    file_path = Path(path)

    if not file_path.exists() or not file_path.is_file():
        raise WorkflowOrderError(
            f"{what} ainda não foi encontrado(a) "
            f"({file_path}). {how_to_fix}"
        )


def ensure_dataset_ready(dataset_path: "str | Path") -> None:
    """
    Garante que o dataset utilizado pelo treinamento do modelo e
    pelo dashboard já foi gerado.
    """

    ensure_file_exists(
        dataset_path,
        what="O dataset de cenários operacionais",
        how_to_fix=(
            "Execute a opção '2 - Gerar Dataset' do menu antes de "
            "continuar."
        ),
    )


def ensure_model_ready(model_path: "str | Path") -> None:
    """
    Garante que o modelo de Machine Learning já foi treinado e
    salvo em disco antes de qualquer previsão (leitura de sensor,
    simulador do dashboard, previsão em lote).
    """

    ensure_file_exists(
        model_path,
        what="O modelo de Machine Learning treinado",
        how_to_fix=(
            "Execute a opção '3 - Treinar Modelo' do menu antes de "
            "continuar (é necessário ter gerado o dataset antes, "
            "com a opção '2')."
        ),
    )


def ensure_database_ready(database_path: "str | Path") -> None:
    """
    Garante que o banco de dados SQLite já foi criado (tabelas
    ``sensors``/``sensor_readings``) antes de qualquer tentativa de
    persistir uma leitura.

    Verifica não apenas a existência do arquivo, mas também que a
    tabela ``sensor_readings`` já foi criada - um arquivo `.db`
    vazio (por exemplo, criado por engano por outro processo) não é
    suficiente.
    """

    import sqlite3

    ensure_file_exists(
        database_path,
        what="O banco de dados",
        how_to_fix=(
            "Execute a opção '4 - Preparar Banco de Dados' do menu "
            "antes de continuar."
        ),
    )

    try:
        connection = sqlite3.connect(database_path)

        try:
            cursor = connection.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type='table' AND name='sensor_readings'"
            )

            table_exists = cursor.fetchone() is not None

        finally:
            connection.close()

    except sqlite3.Error as error:
        raise WorkflowOrderError(
            "Não foi possível verificar o banco de dados "
            f"({database_path}): {error}. Execute a opção "
            "'4 - Preparar Banco de Dados' do menu."
        ) from error

    if not table_exists:
        raise WorkflowOrderError(
            "O banco de dados existe, mas a tabela 'sensor_readings' "
            "ainda não foi criada. Execute a opção "
            "'4 - Preparar Banco de Dados' do menu antes de continuar."
        )
