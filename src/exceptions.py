# ==========================================================
# AgroGuardian AI - Exceções da aplicação
# ==========================================================

"""
Hierarquia de exceções customizadas do AgroGuardian AI.

Padronizar os tipos de erro permite que a camada de apresentação
(menu de linha de comando e dashboard) trate cada situação de forma
específica e exiba uma mensagem clara para o usuário final -
operador de máquinas, gestor de frota, técnico de manutenção ou
analista da seguradora - em vez de expor um traceback genérico.

Todas as exceções herdam de AgroGuardianError, o que permite tanto
capturar qualquer erro conhecido da aplicação (``except
AgroGuardianError``) quanto tratar um tipo específico quando
necessário.
"""


class AgroGuardianError(Exception):
    """Erro base de todas as exceções previstas da aplicação."""


class DataValidationError(AgroGuardianError, ValueError):
    """
    Levantada quando um dado recebido é inconsistente, incompleto
    ou incompatível com o esperado.

    Cobre, por exemplo:

    - leitura de sensor com campo ausente ou fora do padrão;
    - registro de risco com valor fora do enum
      LOW/MEDIUM/HIGH/CRITICAL;
    - dataset ou arquivo CSV sem as colunas exigidas pelo modelo.

    Herda também de ``ValueError`` para manter compatibilidade com
    trechos do código que já esperavam esse tipo de exceção.
    """


class SensorReadingError(AgroGuardianError):
    """
    Levantada quando a leitura Serial do ESP32 (ou do simulador
    Wokwi) não pode ser obtida ou interpretada.
    """


class DatabaseError(AgroGuardianError):
    """
    Levantada quando ocorre um problema ao conectar, configurar ou
    gravar informações no banco de dados SQLite.
    """


class ModelPredictionError(AgroGuardianError):
    """
    Levantada quando o modelo de Machine Learning não está
    disponível ou não consegue gerar uma previsão a partir dos
    dados informados.
    """

class WorkflowOrderError(AgroGuardianError):
    """
    Levantada quando o usuário tenta executar uma opção do menu (ou
    do dashboard) cujo pré-requisito ainda não foi cumprido - por
    exemplo, treinar o modelo antes de gerar o dataset, ou abrir o
    dashboard antes de existir um dataset processado.

    Em vez de deixar a aplicação falhar com um erro técnico (ex.:
    ``FileNotFoundError``) vindo de uma camada mais profunda, essa
    exceção é levantada explicitamente pela camada de validação
    (``src/validation.py``) assim que o pré-requisito é checado,
    com uma mensagem que já indica ao usuário qual opção do menu
    executar antes.
    """