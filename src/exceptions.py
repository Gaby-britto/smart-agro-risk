# ==========================================================
# AgroGuardian AI - Exceções da aplicação
# Sprint 4 - Consolidação do MVP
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
