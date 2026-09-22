"""
Ajusta o sys.path para que os testes consigam importar os módulos
da aplicação exatamente como main.py e dashboard/app.py fazem em
tempo de execução.

Este projeto não é distribuído como um pacote Python instalável
(não há setup.py/pyproject.toml com uma entrada de build), então os
módulos são resolvidos por caminho, assim como o restante da
aplicação já faz:

- a raiz do projeto é adicionada para permitir
  ``from database.sensor_repository import ...`` e
  ``from src.database_setup import ...``;
- a pasta ``src/`` é adicionada para permitir
  ``from risk.risk_service import ...``,
  ``from validation import ...``, etc.

Basta importar este módulo (por efeito colateral) no início de
cada arquivo de teste:

    import _pathsetup  # noqa: F401
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIRECTORY = PROJECT_ROOT / "src"

for path in (PROJECT_ROOT, SRC_DIRECTORY):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
