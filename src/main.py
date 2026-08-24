import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from menu import start_menu
from logger import get_logger

logger = get_logger()

if __name__ == "__main__":
    logger.info("Sistema iniciado")
    start_menu()