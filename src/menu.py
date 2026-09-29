import subprocess
import sys
from pathlib import Path

from sensors.serial_sensor_reader import (
    read_sensor_data
)

from ml.prediction_service import (
    get_prediction
)

from sensors.sensor_data_service import (
    save_sensor_readings
)

# NOVO: persistência no banco de dados
from database.sensor_repository import (
    save_sensor_record
)

from config import (
    DATABASE_PATH,
    DEFAULT_EQUIPMENT_ID,
    DEFAULT_OPERATION_TYPE,
    DEFAULT_REGION,
    EQUIPMENT_IDS,
    OPERATION_TYPES,
    OPERATIONAL_REGIONS,
)

from exceptions import (
    AgroGuardianError,
    DatabaseError,
    DataValidationError,
    ModelPredictionError,
    SensorReadingError,
    WorkflowOrderError,
)

from logger import (
    get_logger,
    log_event,
    read_recent_log_lines,
)

from validation import (
    ensure_dataset_ready,
    ensure_model_ready,
    ensure_database_ready,
)


PROJECT_ROOT = (
    Path(__file__)
    .resolve()
    .parent
    .parent
)

# Caminhos verificados pelas checagens de pré-requisito (ver
# src/validation.py) antes de opções do menu que dependem deles.
DATASET_PATH = (
    PROJECT_ROOT / "data" / "dataset_agroguardian.csv"
)

MODEL_PATH = (
    PROJECT_ROOT / "models" / "operational_risk_model.joblib"
)

logger = get_logger()


# ==========================================================
# Contexto operacional atual (região / equipamento / operação)
# ==========================================================
#
# Cada leitura salva no banco (opção '1') é marcada com o
# equipamento, a região e o tipo de operação vigentes no momento -
# é esse contexto que permite ao dashboard segmentar o histórico
# real de leituras (ver database/sensor_repository.py e
# dashboard/app.py). O valor inicial vem de src/config.py
# (sobrescrevível via .env); a opção '7' do menu permite trocá-lo
# durante a execução, sem precisar editar o .env.

current_context = {
    "region": DEFAULT_REGION,
    "equipment_id": DEFAULT_EQUIPMENT_ID,
    "operation_type": DEFAULT_OPERATION_TYPE,
}


def _prompt_choice(title: str, options: list) -> str:
    """
    Exibe uma lista numerada de opções e devolve a opção escolhida.

    Entrada inválida (não numérica ou fora do intervalo) não trava
    o menu: a opção atual é mantida e um aviso é exibido, seguindo
    o mesmo princípio de nunca deixar uma entrada inesperada
    derrubar a aplicação.
    """

    print(f"\n{title}")

    for index, option in enumerate(options, start=1):
        print(f"  {index} - {option}")

    raw_choice = input("Escolha o número da opção: ").strip()

    if not raw_choice.isdigit() or not (1 <= int(raw_choice) <= len(options)):
        print("\n⚠️  Opção inválida. O valor atual foi mantido.")
        return None

    return options[int(raw_choice) - 1]


def select_operational_context() -> None:
    """
    Permite ao usuário trocar a região, o equipamento e/ou o tipo
    de operação usados nas próximas leituras salvas no banco
    (opção '1' do menu).
    """

    print(
        "\n"
        + "=" * 50
    )

    print(
        "CONTEXTO OPERACIONAL ATUAL"
    )

    print(
        "=" * 50
    )

    print(
        f"Região: {current_context['region']}"
    )

    print(
        f"Equipamento: {current_context['equipment_id']}"
    )

    print(
        f"Tipo de operação: {current_context['operation_type']}"
    )

    region_choice = _prompt_choice("Nova região:", OPERATIONAL_REGIONS)

    if region_choice is not None:
        current_context["region"] = region_choice

    equipment_choice = _prompt_choice("Novo equipamento:", EQUIPMENT_IDS)

    if equipment_choice is not None:
        current_context["equipment_id"] = equipment_choice

    operation_choice = _prompt_choice(
        "Novo tipo de operação:", OPERATION_TYPES
    )

    if operation_choice is not None:
        current_context["operation_type"] = operation_choice

    log_event(
        "selecionar_contexto",
        status="OK",
        regiao=current_context["region"],
        equipamento=current_context["equipment_id"],
        tipo_operacao=current_context["operation_type"],
    )

    print(
        "\n✅ Contexto operacional atualizado! As próximas leituras "
        "salvas no banco (opção '1') usarão:"
    )

    print(
        f"    {current_context['region']} • "
        f"{current_context['equipment_id']} • "
        f"{current_context['operation_type']}"
    )


# ==========================================================
# Execução de scripts Python
# ==========================================================

def run_python_script(
    script_path: str
) -> None:
    """
    Executa um script Python utilizando o mesmo
    interpretador usado pelo menu.

    O diretório de execução é mantido na raiz do projeto
    para garantir que caminhos relativos como data/ e
    database/ funcionem corretamente.
    """

    subprocess.run(
        [
            sys.executable,
            script_path
        ],
        cwd=PROJECT_ROOT,
        check=True
    )


# ==========================================================
# Leitura dos sensores
# ==========================================================

def show_sensor_readings() -> None:
    """
    Realiza uma leitura do ESP32, complementa os dados
    com informações climáticas, calcula o risco operacional
    e executa a previsão do modelo de Machine Learning.

    Após a previsão, o snapshot completo é salvo no banco
    de dados.

    Pressupõe que o modelo já foi treinado e que o banco de
    dados já foi preparado - ver as checagens de pré-requisito
    em ``start_menu``.
    """

    print(
        "\nAguardando leitura dos sensores..."
    )

    log_event("leitura_sensor", status="INICIADO")

    readings = read_sensor_data()

    # ======================================================
    # Previsão por Machine Learning
    # ======================================================

    prediction = get_prediction(
        readings
    )

    readings["predicted_risk"] = (
        prediction["predicted_risk"]
    )

    readings["predictive_risk_score"] = (
        prediction[
            "predictive_risk_score"
        ]
    )

    readings["risk_probabilities"] = (
        prediction["risk_probabilities"]
    )

    log_event(
        "previsao_ml",
        status="OK",
        predicted_risk=readings["predicted_risk"],
        predictive_risk_score=readings["predictive_risk_score"],
    )

    # ======================================================
    # Persistência do snapshot completo
    # ======================================================
    #
    # Neste momento todos os dados necessários já foram
    # consolidados:
    #
    # - sensores;
    # - clima;
    # - riscos determinísticos;
    # - previsão de Machine Learning;
    # - score preditivo;
    #
    # risk_probabilities continua apenas em memória e não
    # é persistido na tabela sensor_readings.
    # ======================================================

    save_sensor_record(
        readings,
        region=current_context["region"],
        equipment_id=current_context["equipment_id"],
        operation_type=current_context["operation_type"],
    )

    # Mantém também o salvamento local já existente.
    save_sensor_readings(
        readings
    )

    log_event(
        "persistencia_bd",
        status="OK",
        operational_risk=readings.get("operational_risk"),
        predicted_risk=readings["predicted_risk"],
        regiao=current_context["region"],
        equipamento=current_context["equipment_id"],
        tipo_operacao=current_context["operation_type"],
    )

    print(
        "\nLeitura recebida com sucesso!"
    )

    # ======================================================
    # Dados dos sensores
    # ======================================================

    print(
        "\n"
        + "=" * 50
    )

    print(
        "DADOS DOS SENSORES"
    )

    print(
        "=" * 50
    )

    print(
        "Umidade do solo: "
        f"{readings['soil_moisture']:.1f}%"
    )

    print(
        "Inclinação longitudinal (Pitch): "
        f"{readings['pitch']:.1f}°"
    )

    print(
        "Inclinação lateral (Roll): "
        f"{readings['roll']:.1f}°"
    )

    print(
        "Distância do corpo d'água: "
        f"{readings['water_distance']:.1f} m"
    )

    # ======================================================
    # Dados climáticos
    # ======================================================

    print(
        "\n"
        + "=" * 50
    )

    print(
        "DADOS CLIMÁTICOS"
    )

    print(
        "=" * 50
    )

    print(
        "Precipitação acumulada: "
        f"{readings['precipitation_mm']:.1f} mm"
    )

    # ======================================================
    # Análise determinística
    # ======================================================

    print(
        "\n"
        + "=" * 50
    )

    print(
        "ANÁLISE DE RISCO"
    )

    print(
        "=" * 50
    )

    print(
        "Risco - Umidade do solo: "
        f"{readings['soil_risk']}"
    )

    print(
        "Risco - Pitch: "
        f"{readings['pitch_risk']}"
    )

    print(
        "Risco - Roll: "
        f"{readings['roll_risk']}"
    )

    print(
        "Risco - Corpo d'água: "
        f"{readings['water_risk']}"
    )

    print(
        "Risco - Precipitação: "
        f"{readings['precipitation_risk']}"
    )

    print(
        "\nRisco operacional: "
        f"{readings['operational_risk']}"
    )

    # ======================================================
    # Previsão por Machine Learning
    # ======================================================

    print(
        "\n"
        + "=" * 50
    )

    print(
        "PREVISÃO MACHINE LEARNING"
    )

    print(
        "=" * 50
    )

    print(
        "Risco previsto: "
        f"{readings['predicted_risk']}"
    )

    print(
        "Score preditivo: "
        f"{readings['predictive_risk_score']:.2f}/100"
    )

    print(
        "\nProbabilidades:"
    )

    probabilities = (
        readings["risk_probabilities"]
    )

    for risk_level in [
        "LOW",
        "MEDIUM",
        "HIGH",
        "CRITICAL"
    ]:

        probability = (
            probabilities.get(
                risk_level,
                0.0
            )
        )

        print(
            f"- {risk_level}: "
            f"{probability:.2%}"
        )


# ==========================================================
# Visualização de logs (rastreabilidade)
# ==========================================================

def show_recent_logs(limit: int = 30) -> None:
    """
    Exibe no console as últimas ``limit`` linhas do arquivo de log
    (``logs/app.log``), para que o usuário consiga auditar o que o
    sistema fez - entradas, saídas e decisões - sem precisar abrir
    o arquivo manualmente.
    """

    lines = read_recent_log_lines(limit)

    print(
        "\n"
        + "=" * 50
    )

    print(
        f"ÚLTIMOS {limit} REGISTROS DE LOG"
    )

    print(
        "=" * 50
    )

    if not lines:
        print(
            "\nNenhum registro encontrado ainda em logs/app.log."
        )
        return

    for line in lines:
        print(line)


# ==========================================================
# Mensagens amigáveis por tipo de erro conhecido
# ==========================================================

def _print_known_error(title: str, error: AgroGuardianError) -> None:
    """
    Exibe uma mensagem curta e específica para um erro previsto da
    aplicação (ver src/exceptions.py), em vez de um traceback
    técnico. O detalhamento completo continua disponível em
    logs/app.log (opção '6' do menu) para quem precisar investigar.
    """

    print(
        f"\n⚠️  {title}"
    )

    print(
        f"    {error}"
    )


# ==========================================================
# Menu principal
# ==========================================================

def start_menu() -> None:

    while True:

        print(
            "\n"
            + "=" * 50
        )

        print(
            "🌱 AGROGUARDIAN AI"
        )

        print(
            "=" * 50
        )

        print(
            f"📍 Contexto atual: {current_context['region']} • "
            f"{current_context['equipment_id']} • "
            f"{current_context['operation_type']}"
        )

        print(
            "-" * 50
        )

        print(
            "1 - Exibir leitura dos sensores"
        )

        print(
            "2 - Gerar Dataset"
        )

        print(
            "3 - Treinar Modelo"
        )

        print(
            "4 - Preparar Banco de Dados"
        )

        print(
            "5 - Abrir Dashboard"
        )

        print(
            "6 - Visualizar logs (rastreabilidade)"
        )

        print(
            "7 - Selecionar contexto operacional "
            "(região/equipamento/operação)"
        )

        print(
            "0 - Sair"
        )

        option = input(
            "\nEscolha uma opção: "
        )

        log_event("menu_opcao", status="OK", opcao=option)

        try:

            # ------------------------------------------------
            # Leitura dos sensores
            # ------------------------------------------------

            if option == "1":

                # Pré-requisitos: modelo treinado (opção 3) e
                # banco de dados preparado (opção 4). Checar aqui
                # evita que o usuário só descubra o problema
                # depois de já ter esperado a leitura do sensor.
                ensure_model_ready(MODEL_PATH)
                ensure_database_ready(DATABASE_PATH)

                show_sensor_readings()

            # ------------------------------------------------
            # Geração do dataset
            # ------------------------------------------------

            elif option == "2":

                print(
                    "\nGerando dataset..."
                )

                run_python_script(
                    "src/dataset_generator.py"
                )

                log_event("gerar_dataset", status="OK")

            # ------------------------------------------------
            # Treinamento do modelo
            # ------------------------------------------------

            elif option == "3":

                # Pré-requisito: dataset gerado (opção 2).
                ensure_dataset_ready(DATASET_PATH)

                run_python_script(
                    "src/model.py"
                )

                log_event("treinar_modelo", status="OK")

            # ------------------------------------------------
            # Banco de dados
            # ------------------------------------------------

            elif option == "4":

                run_python_script(
                    "src/database_setup.py"
                )

                log_event("preparar_banco", status="OK")

            # ------------------------------------------------
            # Dashboard
            # ------------------------------------------------

            elif option == "5":

                # Pré-requisitos: dataset gerado (opção 2) e
                # modelo treinado (opção 3) - o dashboard exibe
                # análises sobre o dataset e usa o modelo para
                # prever o risco de cada cenário.
                ensure_dataset_ready(DATASET_PATH)
                ensure_model_ready(MODEL_PATH)

                log_event("abrir_dashboard", status="OK")

                subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "streamlit",
                        "run",
                        "dashboard/app.py"
                    ],
                    cwd=PROJECT_ROOT,
                    check=True
                )

            # ------------------------------------------------
            # Logs / rastreabilidade
            # ------------------------------------------------

            elif option == "6":

                show_recent_logs()

            # ------------------------------------------------
            # Contexto operacional (região/equipamento/operação)
            # ------------------------------------------------

            elif option == "7":

                select_operational_context()

            # ------------------------------------------------
            # Encerramento
            # ------------------------------------------------

            elif option == "0":

                print(
                    "\nEncerrando sistema..."
                )

                log_event("encerrar_sistema", status="OK")

                break

            else:

                print(
                    "\nOpção inválida."
                )

        # ----------------------------------------------------
        # Pré-requisito do menu não cumprido
        # ----------------------------------------------------
        # Ex.: tentar treinar o modelo antes de gerar o dataset,
        # ou abrir o dashboard antes de treinar o modelo.

        except WorkflowOrderError as error:

            log_event(
                "menu_opcao",
                status="REJEITADO",
                opcao=option,
                motivo=str(error),
            )

            _print_known_error(
                "Esta opção ainda não pode ser executada:",
                error,
            )

        # ----------------------------------------------------
        # Falha na comunicação com os sensores (ESP32 / Wokwi)
        # ----------------------------------------------------

        except SensorReadingError as error:

            log_event(
                "leitura_sensor", status="ERRO", motivo=str(error)
            )

            _print_known_error(
                "Não foi possível ler os sensores:",
                error,
            )

        # ----------------------------------------------------
        # Dado inconsistente/incompleto
        # ----------------------------------------------------

        except DataValidationError as error:

            log_event(
                "validacao_dados", status="ERRO", motivo=str(error)
            )

            _print_known_error(
                "Dado inválido ou incompleto:",
                error,
            )

        # ----------------------------------------------------
        # Falha no modelo de Machine Learning
        # ----------------------------------------------------

        except ModelPredictionError as error:

            log_event(
                "previsao_ml", status="ERRO", motivo=str(error)
            )

            _print_known_error(
                "Não foi possível gerar a previsão:",
                error,
            )

        # ----------------------------------------------------
        # Falha no banco de dados
        # ----------------------------------------------------

        except DatabaseError as error:

            log_event(
                "acesso_banco", status="ERRO", motivo=str(error)
            )

            _print_known_error(
                "Erro no banco de dados:",
                error,
            )

        # ----------------------------------------------------
        # Qualquer outro erro conhecido da aplicação
        # ----------------------------------------------------

        except AgroGuardianError as error:

            log_event(
                "menu_opcao", status="ERRO", opcao=option, motivo=str(error)
            )

            _print_known_error(
                "Não foi possível concluir a operação:",
                error,
            )

        # ----------------------------------------------------
        # Scripts executados via subprocess (opções 2, 3, 4, 5)
        # ----------------------------------------------------

        except subprocess.CalledProcessError as error:

            log_event(
                "menu_opcao",
                status="ERRO",
                opcao=option,
                motivo=f"código de saída {error.returncode}",
            )

            print(
                "\nNão foi possível concluir a operação "
                f"(código {error.returncode})."
            )

            print(
                "    Consulte a opção '6 - Visualizar logs' "
                "para mais detalhes."
            )

        # ----------------------------------------------------
        # Última barreira: qualquer erro não previsto.
        #
        # O traceback completo vai para o log (rastreável pela
        # opção 6), mas o usuário final vê uma mensagem curta -
        # a aplicação nunca deve travar por conta de uma exceção
        # não tratada.
        # ----------------------------------------------------

        except Exception as error:

            logger.exception(
                "Erro inesperado na opção '%s' do menu.", option
            )

            print(
                "\n❌ Ocorreu um erro inesperado ao realizar a "
                "operação:"
            )

            print(
                f"    {error}"
            )

            print(
                "    O sistema continua em execução. Consulte a "
                "opção '6 - Visualizar logs' para mais detalhes."
            )