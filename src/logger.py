# ==========================================================
# AgroGuardian AI - Logging e rastreabilidade
# ==========================================================

"""
Configuração centralizada de logging do AgroGuardian AI.

Esta Sprint (4) evolui o logger de uma configuração mínima
(``logging.basicConfig`` escrevendo em um único arquivo, sem
rotação e sem contexto) para uma camada de **rastreabilidade**
capaz de sustentar auditoria e explicabilidade do score de risco,
conforme exigido pelo desafio:

- o nível de log passa a respeitar ``AGROGUARDIAN_LOG_LEVEL``
  (``src/config.py`` / ``.env``), em vez de estar fixo em
  ``INFO``;
- o arquivo de log agora sofre rotação por tamanho
  (``logs/app.log``, ``logs/app.log.1``, ...), evitando que um
  arquivo cresça indefinidamente durante a vida do projeto;
- o formato passa a incluir o módulo, a função e a linha de
  origem de cada registro, facilitando localizar a causa de um
  problema;
- eventos de severidade WARNING ou superior também aparecem no
  console (menu / dashboard), para que quem está operando o
  sistema veja imediatamente quando algo saiu do esperado -
  além de já estar registrado em log;
- ``log_event`` padroniza o registro de entradas, saídas e
  decisões do sistema (leitura de sensor, treino de modelo,
  persistência no banco, previsão do modelo, navegação no menu),
  em um formato único que facilita auditoria;
- ``read_recent_log_lines`` permite reaproveitar o próprio
  arquivo de log como uma tela de auditoria dentro do menu e do
  dashboard, sem exigir acesso direto ao sistema de arquivos.

``get_logger()`` continua sendo o único ponto de entrada usado
pelo restante da aplicação (``main.py``, ``menu.py``,
``validation.py``, ``ml/prediction_service.py``,
``sensors/serial_sensor_reader.py``,
``weather/weather_data_service.py``, ...), portanto nenhum desses
módulos precisa ser alterado para se beneficiar desta evolução.
"""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

try:
    # config.py já centraliza a leitura de variáveis de ambiente
    # (.env) com valores padrão seguros. Importado de forma
    # defensiva para que logger.py continue funcionável mesmo se
    # for carregado isoladamente, fora do restante da aplicação
    # (por exemplo, em uma ferramenta externa).
    from config import LOG_LEVEL as _CONFIGURED_LOG_LEVEL
except Exception:  # pragma: no cover - fallback defensivo
    _CONFIGURED_LOG_LEVEL = "INFO"


# ==========================================================
# Caminhos do log
# ==========================================================

LOG_DIR = Path(__file__).resolve().parent.parent / "logs"
LOG_DIR.mkdir(exist_ok=True)

LOG_FILE = LOG_DIR / "app.log"

# Cada arquivo fica limitado a ~1 MB; até 5 arquivos antigos são
# mantidos (app.log.1 ... app.log.5) antes de serem descartados.
# Isso garante um histórico útil para auditoria sem deixar a pasta
# logs/ crescer sem limite.
MAX_LOG_FILE_BYTES = 1_000_000
BACKUP_LOG_FILE_COUNT = 5

LOG_FORMAT = (
    "%(asctime)s | %(levelname)-8s | %(module)s.%(funcName)s:%(lineno)d "
    "| %(message)s"
)

_VALID_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}


def _resolve_log_level() -> int:
    """Converte o nível configurado (texto) em uma constante de logging."""

    level_name = str(_CONFIGURED_LOG_LEVEL or "INFO").upper()

    if level_name not in _VALID_LEVELS:
        level_name = "INFO"

    return getattr(logging, level_name, logging.INFO)


def _build_logger() -> logging.Logger:
    """
    Cria (uma única vez) o logger "AgroGuardian" com:

    - um ``RotatingFileHandler`` (rastreabilidade completa, em
      disco, incluindo mensagens DEBUG/INFO);
    - um ``StreamHandler`` no console, restrito a WARNING ou
      acima, para não poluir a saída do menu/dashboard com
      mensagens rotineiras, mas ainda assim alertar o usuário
      no momento em que algo relevante acontece.
    """

    application_logger = logging.getLogger("AgroGuardian")

    # Evita duplicar handlers caso get_logger() (ou a própria
    # importação do módulo) ocorra mais de uma vez no mesmo
    # processo - por exemplo, quando main.py e um teste importam
    # logger.py de formas ligeiramente diferentes.
    if application_logger.handlers:
        return application_logger

    application_logger.setLevel(_resolve_log_level())
    application_logger.propagate = False

    formatter = logging.Formatter(LOG_FORMAT)

    file_handler = RotatingFileHandler(
        LOG_FILE,
        maxBytes=MAX_LOG_FILE_BYTES,
        backupCount=BACKUP_LOG_FILE_COUNT,
        encoding="utf-8",
    )
    file_handler.setLevel(_resolve_log_level())
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)
    console_handler.setFormatter(formatter)

    application_logger.addHandler(file_handler)
    application_logger.addHandler(console_handler)

    return application_logger


def get_logger() -> logging.Logger:
    """Retorna o logger único da aplicação (compatível com o uso anterior)."""

    return _build_logger()


# ==========================================================
# Registro estruturado de eventos (rastreabilidade)
# ==========================================================

def log_event(
    action: str,
    *,
    status: str = "OK",
    logger: logging.Logger | None = None,
    **details,
) -> None:
    """
    Registra, em um formato único e pesquisável, um evento de
    entrada, saída ou decisão do sistema.

    Pensado para responder, a partir do arquivo de log, perguntas
    como "quando o modelo foi treinado?", "quantas leituras vieram
    de qual região?" ou "por que este registro foi rejeitado?" -
    sustentando a auditoria e a explicabilidade do score de risco
    exigidas pelo desafio.

    Parâmetros
    ----------
    action:
        Nome curto e estável da ação (ex.: "leitura_sensor",
        "previsao_ml", "persistencia_bd", "menu_opcao").
    status:
        "OK", "REJEITADO", "ERRO", etc. Usado para filtrar
        rapidamente o log por resultado.
    logger:
        Logger a ser usado; por padrão, o logger da aplicação.
    **details:
        Pares chave/valor adicionais relevantes para o evento
        (ex.: risco previsto, score, região, motivo do erro).
        Valores são convertidos para texto e nunca fazem a chamada
        falhar, mesmo que contenham tipos não triviais.

    Exemplo
    -------
    >>> log_event(
    ...     "previsao_ml",
    ...     status="OK",
    ...     predicted_risk="HIGH",
    ...     predictive_risk_score=72.5,
    ... )
    """

    active_logger = logger if logger is not None else get_logger()

    try:
        detail_text = ", ".join(
            f"{key}={value}" for key, value in details.items()
        )
    except Exception:  # pragma: no cover - defensivo
        detail_text = str(details)

    message = f"[{action}] status={status}"

    if detail_text:
        message = f"{message} | {detail_text}"

    if status.upper() in {"ERRO", "ERROR", "FALHA"}:
        active_logger.error(message)
    elif status.upper() in {"REJEITADO", "AVISO", "WARNING"}:
        active_logger.warning(message)
    else:
        active_logger.info(message)


# ==========================================================
# Leitura do log (auditoria via menu / dashboard)
# ==========================================================

def read_recent_log_lines(limit: int = 50) -> list[str]:
    """
    Retorna as últimas ``limit`` linhas do arquivo de log atual.

    Utilizada pelo menu (opção "Visualizar logs") e pelo dashboard
    (painel de rastreabilidade), para que o operador, o gestor de
    frota ou o analista da seguradora consigam auditar o que o
    sistema fez sem precisar acessar o arquivo diretamente.

    Retorna uma lista vazia (em vez de levantar uma exceção) caso
    o arquivo de log ainda não exista - por exemplo, na primeira
    execução do sistema.
    """

    if not LOG_FILE.exists():
        return []

    try:
        with open(LOG_FILE, "r", encoding="utf-8", errors="replace") as file:
            lines = file.readlines()
    except OSError:
        return []

    return [line.rstrip("\n") for line in lines[-limit:]]