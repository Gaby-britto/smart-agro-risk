import logging
from pathlib import Path

# Caminho da pasta logs
LOG_DIR = Path(__file__).resolve().parent.parent / "logs"

# Cria a pasta logs caso não exista
LOG_DIR.mkdir(exist_ok=True)

# Arquivo de log
LOG_FILE = LOG_DIR / "app.log"

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding="utf-8"
)


def get_logger():
    return logging.getLogger("AgroGuardian")