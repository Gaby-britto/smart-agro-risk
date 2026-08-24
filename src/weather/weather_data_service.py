# ==========================================================
# Serviço de dados climáticos
# Integração com API Open-Meteo
# ==========================================================

import requests

from logger import get_logger


logger = get_logger()


# ==========================================================
# Localização monitorada
# São Paulo - SP
# ==========================================================

LATITUDE = -23.5505
LONGITUDE = -46.6333


# ==========================================================
# API
# ==========================================================

API_URL = "https://api.open-meteo.com/v1/forecast"


def get_precipitation_mm() -> float:
    """
    Obtém a precipitação acumulada do dia através
    da API climática Open-Meteo.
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

        logger.info(
            f"Precipitação obtida: {precipitation} mm."
        )

        return float(precipitation)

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