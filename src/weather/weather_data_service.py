# ==========================================================
# Serviço de dados climáticos
# Integração com API Open-Meteo
# ==========================================================

import math

import requests

from config import WEATHER_LATITUDE, WEATHER_LONGITUDE
from logger import get_logger


logger = get_logger()


# ==========================================================
# Localização monitorada
# ==========================================================

# Os valores padrão correspondem a São Paulo - SP e podem ser
# customizados através das variáveis de ambiente
# AGROGUARDIAN_WEATHER_LATITUDE / AGROGUARDIAN_WEATHER_LONGITUDE
# (ver .env.example e src/config.py).
LATITUDE = WEATHER_LATITUDE
LONGITUDE = WEATHER_LONGITUDE


# ==========================================================
# API
# ==========================================================

API_URL = "https://api.open-meteo.com/v1/forecast"

# Limite superior fisicamente plausível para precipitação diária
# acumulada (mm). Utilizado apenas como salvaguarda contra
# respostas inesperadas da API externa.
MAX_PLAUSIBLE_PRECIPITATION_MM = 500.0


def get_precipitation_mm() -> float:
    """
    Obtém a precipitação acumulada do dia através
    da API climática Open-Meteo.

    Em caso de falha na chamada, de resposta incompleta ou de um
    valor fisicamente implausível (negativo, não numérico ou muito
    acima do esperado), o erro é registrado no log e a função
    retorna 0.0 - garantindo que uma instabilidade da API externa
    nunca interrompa o fluxo de leitura dos sensores.
    """

    try:

        logger.info(
            "Iniciando consulta de dados climáticos na API Open-Meteo."
        )

        response = requests.get(
            API_URL,
            params={
                "latitude": LATITUDE,
                "longitude": LONGITUDE,
                "daily": "precipitation_sum",
                "timezone": "America/Sao_Paulo"
            },
            timeout=10
        )

        response.raise_for_status()

        logger.info(
            "Dados climáticos recebidos com sucesso da API."
        )

        data = response.json()

        precipitation = data[
            "daily"
        ][
            "precipitation_sum"
        ][0]

        precipitation = float(precipitation)

        if not math.isfinite(precipitation):
            logger.warning(
                "API climática retornou um valor não numérico "
                "(NaN/infinito) para a precipitação. Utilizando 0.0."
            )
            return 0.0

        if precipitation < 0:
            logger.warning(
                "API climática retornou precipitação negativa "
                "(%s mm). Ajustando para 0.0.",
                precipitation,
            )
            return 0.0

        if precipitation > MAX_PLAUSIBLE_PRECIPITATION_MM:
            logger.warning(
                "API climática retornou precipitação acima do "
                "limite plausível (%s mm). Ajustando para %s mm.",
                precipitation,
                MAX_PLAUSIBLE_PRECIPITATION_MM,
            )
            return MAX_PLAUSIBLE_PRECIPITATION_MM

        logger.info(
            f"Precipitação obtida: {precipitation} mm."
        )

        return precipitation

    except requests.RequestException as error:

        logger.error(
            f"Erro ao obter dados climáticos da API: {error}"
        )

        return 0.0

    except (
        KeyError,
        IndexError,
        TypeError,
        ValueError
    ) as error:

        logger.error(
            f"Erro ao processar os dados climáticos: {error}"
        )

        return 0.0
