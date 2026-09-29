# ==========================================================
# AgroGuardian AI - Configuração centralizada
# ==========================================================

"""
Configuração centralizada do AgroGuardian AI.

Carrega variáveis de ambiente (arquivo ``.env`` na raiz do
projeto) utilizadas para customizar caminhos, coordenadas e
parâmetros de integração sem alterar o código-fonte, seguindo boas
práticas de segurança (ver seção "Segurança e Rastreabilidade" do
README).

Todas as variáveis possuem um valor padrão idêntico ao
comportamento anterior do projeto, portanto a aplicação continua
funcionando normalmente mesmo sem um arquivo ``.env`` - o que é
importante para não quebrar a experiência de quem já está com o
projeto clonado.

Consulte ``.env.example`` para a lista completa de variáveis
suportadas.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Carrega o arquivo .env (se existir) uma única vez, na primeira
# vez que este módulo é importado. Caso o arquivo não exista,
# load_dotenv simplesmente não faz nada - nenhuma exceção é
# levantada.
load_dotenv(PROJECT_ROOT / ".env")


def get_str(name: str, default: str) -> str:
    """Lê uma variável de ambiente textual, com valor padrão."""

    value = os.getenv(name)
    return value if value not in (None, "") else default


def get_float(name: str, default: float) -> float:
    """Lê uma variável de ambiente numérica (float), com valor padrão."""

    value = os.getenv(name)

    if value in (None, ""):
        return default

    try:
        return float(value)
    except ValueError:
        return default


def get_int(name: str, default: int) -> int:
    """Lê uma variável de ambiente numérica (int), com valor padrão."""

    value = os.getenv(name)

    if value in (None, ""):
        return default

    try:
        return int(value)
    except ValueError:
        return default


# ==========================================================
# Banco de dados
# ==========================================================

# Caminho do arquivo SQLite. Pode ser relativo (à raiz do projeto)
# ou absoluto.
DATABASE_PATH = PROJECT_ROOT / get_str(
    "AGROGUARDIAN_DB_PATH",
    "database/agroguardian.db",
)


# ==========================================================
# API climática (Open-Meteo)
# ==========================================================

WEATHER_LATITUDE = get_float(
    "AGROGUARDIAN_WEATHER_LATITUDE",
    -23.5505,
)

WEATHER_LONGITUDE = get_float(
    "AGROGUARDIAN_WEATHER_LONGITUDE",
    -46.6333,
)


# ==========================================================
# Comunicação Serial (ESP32 / Wokwi)
# ==========================================================

SERIAL_URL = get_str(
    "AGROGUARDIAN_SERIAL_URL",
    "rfc2217://localhost:4000",
)

SERIAL_BAUD_RATE = get_int(
    "AGROGUARDIAN_SERIAL_BAUD_RATE",
    115200,
)

SERIAL_TIMEOUT = get_int(
    "AGROGUARDIAN_SERIAL_TIMEOUT",
    5,
)


# ==========================================================
# Log
# ==========================================================

LOG_LEVEL = get_str(
    "AGROGUARDIAN_LOG_LEVEL",
    "INFO",
)

# ==========================================================
# Contexto operacional (equipamento / região / tipo de operação)
# ==========================================================
#
# Usado para segmentar as leituras reais persistidas no banco de
# dados (tabela sensor_readings) por equipamento, região e tipo de
# operação - ver menu.py (seleção do contexto atual antes de uma
# leitura) e dashboard/app.py (filtros e tendência de risco).
#
# Os valores padrão podem ser sobrescritos via .env, mas a lista de
# opções em si (REGIONS/OPERATION_TYPES) é fixa, pois corresponde às
# opções apresentadas nos seletores do menu e do dashboard.

OPERATIONAL_REGIONS = [
    "Sul",
    "Sudeste",
    "Centro-Oeste",
    "Nordeste",
    "Norte",
]

OPERATION_TYPES = [
    "Colheita",
    "Plantio",
    "Pulverização",
    "Preparo de Solo",
]

EQUIPMENT_IDS = [
    f"EQ-{number:02d}"
    for number in range(1, 13)
]

DEFAULT_REGION = get_str(
    "AGROGUARDIAN_DEFAULT_REGION",
    OPERATIONAL_REGIONS[0],
)

DEFAULT_OPERATION_TYPE = get_str(
    "AGROGUARDIAN_DEFAULT_OPERATION_TYPE",
    OPERATION_TYPES[0],
)

DEFAULT_EQUIPMENT_ID = get_str(
    "AGROGUARDIAN_DEFAULT_EQUIPMENT_ID",
    EQUIPMENT_IDS[0],
)