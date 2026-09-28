import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


# ==========================================================
# Configuração de caminhos
# ==========================================================

# Localiza a raiz do projeto a partir da pasta dashboard/.
PROJECT_ROOT = (
    Path(__file__)
    .resolve()
    .parent
    .parent
)

SRC_DIRECTORY = (
    PROJECT_ROOT
    / "src"
)


# Permite importar os módulos localizados dentro de src/.
if str(SRC_DIRECTORY) not in sys.path:
    sys.path.insert(
        0,
        str(SRC_DIRECTORY)
    )

# Permite importar o pacote database/ (fora de src/), usado para
# ler o histórico real de leituras persistidas pelo menu.
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(
        0,
        str(PROJECT_ROOT)
    )


# ==========================================================
# Imports da aplicação
# ==========================================================

from ml.prediction_service import (
    get_prediction
)

from risk.risk_service import (
    evaluate_precipitation_risk,
    evaluate_operational_risk
)

from exceptions import (
    DatabaseError,
    DataValidationError,
    ModelPredictionError,
)

from logger import (
    get_logger,
    log_event,
    read_recent_log_lines,
)

from config import (
    DATABASE_PATH,
    EQUIPMENT_IDS,
    OPERATION_TYPES,
    OPERATIONAL_REGIONS,
)

from database.sensor_repository import fetch_sensor_history

logger = get_logger()


# ==========================================================
# Configuração da página
# ==========================================================

st.set_page_config(
    page_title="AgroGuardian AI",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================================
# Paleta de cores (verde + azul)
# ==========================================================

PALETTE = {
    "green_dark": "#0B3D2E",
    "green": "#1B7A43",
    "green_mid": "#2FA866",
    "green_light": "#8FE3B4",
    "blue_dark": "#0A2540",
    "blue": "#1565C0",
    "blue_mid": "#2E9BF0",
    "blue_light": "#8FD3FE",
    "bg_dark": "#0E1B22",
    "bg_panel": "#132C2E",
    "text_light": "#EAF6F0",
    "text_muted": "#9FBFB4",
}

# Cores semânticas de risco: mantidas reconhecíveis (verde -> azul -> laranja -> vermelho)
# para não comprometer a leitura crítica do painel, mas ajustadas para combinar
# com a paleta verde/azul do restante do dashboard.
RISK_COLORS = {
    "LOW": PALETTE["green_mid"],
    "MEDIUM": PALETTE["blue_mid"],
    "HIGH": "#F2A93B",
    "CRITICAL": "#E14B4B",
}

PLOTLY_TEMPLATE = "plotly_dark"

GREEN_BLUE_SCALE = [
    PALETTE["blue_dark"],
    PALETTE["blue"],
    PALETTE["blue_mid"],
    PALETTE["green_mid"],
    PALETTE["green_light"],
]


# ==========================================================
# CSS customizado
# ==========================================================

st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&family=Inter:wght@400;500;600&display=swap');

    html, body, [class*="css"] {{
        font-family: 'Inter', sans-serif;
    }}

    .stApp {{
        background: radial-gradient(circle at top left, {PALETTE['blue_dark']} 0%, {PALETTE['bg_dark']} 45%, {PALETTE['green_dark']} 130%);
        color: {PALETTE['text_light']};
    }}

    section[data-testid="stSidebar"] {{
        background: linear-gradient(180deg, {PALETTE['bg_panel']} 0%, {PALETTE['blue_dark']} 100%);
        border-right: 1px solid rgba(143, 211, 254, 0.15);
    }}

    /* Cabeçalho principal */
    .agro-hero {{
        background: linear-gradient(120deg, rgba(27,122,67,0.35), rgba(21,101,192,0.35));
        border: 1px solid rgba(143, 211, 254, 0.25);
        border-radius: 20px;
        padding: 2rem 2.2rem;
        margin-bottom: 1.6rem;
        box-shadow: 0 10px 40px rgba(0,0,0,0.25);
    }}

    .agro-hero h1 {{
        font-family: 'Poppins', sans-serif;
        font-size: 2.4rem;
        font-weight: 700;
        margin: 0;
        background: linear-gradient(90deg, {PALETTE['green_light']}, {PALETTE['blue_light']});
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }}

    .agro-hero p {{
        color: {PALETTE['text_muted']};
        font-size: 1.05rem;
        margin-top: 0.4rem;
    }}

    /* Cards de métricas customizados */
    .metric-card {{
        background: linear-gradient(145deg, rgba(27,122,67,0.22), rgba(21,101,192,0.18));
        border: 1px solid rgba(143, 211, 254, 0.18);
        border-radius: 16px;
        padding: 1.1rem 1.3rem;
        text-align: left;
        height: 100%;
        transition: transform 0.15s ease, box-shadow 0.15s ease;
    }}

    .metric-card:hover {{
        transform: translateY(-2px);
        box-shadow: 0 8px 24px rgba(47, 168, 102, 0.18);
    }}

    .metric-card .label {{
        color: {PALETTE['text_muted']};
        font-size: 0.82rem;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        margin-bottom: 0.35rem;
    }}

    .metric-card .value {{
        font-family: 'Poppins', sans-serif;
        font-size: 1.9rem;
        font-weight: 700;
        color: {PALETTE['text_light']};
    }}

    .metric-card .icon {{
        font-size: 1.4rem;
        margin-bottom: 0.3rem;
        opacity: 0.85;
    }}

    /* Section headers */
    .section-title {{
        display: flex;
        align-items: center;
        gap: 0.6rem;
        font-family: 'Poppins', sans-serif;
        font-weight: 600;
        font-size: 1.35rem;
        color: {PALETTE['text_light']};
        margin-top: 0.4rem;
        margin-bottom: 0.6rem;
    }}

    .section-divider {{
        height: 1px;
        background: linear-gradient(90deg, rgba(143,227,180,0.5), rgba(143,211,254,0.5), transparent);
        border: none;
        margin: 1.6rem 0;
    }}

    /* Painel de gráfico */
    .chart-panel {{
        background: rgba(19, 44, 46, 0.55);
        border: 1px solid rgba(143, 211, 254, 0.12);
        border-radius: 18px;
        padding: 1rem 1.1rem 0.4rem 1.1rem;
        margin-bottom: 1rem;
    }}

    /* Botões */
    .stButton > button {{
        background: linear-gradient(90deg, {PALETTE['green']}, {PALETTE['blue']});
        color: white;
        border: none;
        border-radius: 10px;
        padding: 0.6rem 1.4rem;
        font-weight: 600;
        letter-spacing: 0.02em;
        transition: filter 0.15s ease;
    }}

    .stButton > button:hover {{
        filter: brightness(1.12);
        color: white;
    }}

    /* Sliders */
    .stSlider [data-baseweb="slider"] > div > div {{
        background: linear-gradient(90deg, {PALETTE['green_mid']}, {PALETTE['blue_mid']});
    }}

    /* Expander */
    .streamlit-expanderHeader {{
        background: rgba(21,101,192,0.12);
        border-radius: 10px;
    }}

    /* Badges de risco */
    .risk-badge {{
        display: inline-block;
        padding: 0.3rem 0.9rem;
        border-radius: 999px;
        font-weight: 700;
        font-size: 0.95rem;
        color: #0E1B22;
    }}

    footer, #MainMenu {{
        visibility: hidden;
    }}

    .agro-footer {{
        text-align: center;
        color: {PALETTE['text_muted']};
        font-size: 0.85rem;
        padding: 1.4rem 0 0.6rem 0;
    }}
    </style>
    """,
    unsafe_allow_html=True
)


# ==========================================================
# Constantes do dashboard
# ==========================================================

RISK_ORDER = [
    "LOW",
    "MEDIUM",
    "HIGH",
    "CRITICAL"
]

RISK_LABELS = {
    "LOW": "Baixo",
    "MEDIUM": "Médio",
    "HIGH": "Alto",
    "CRITICAL": "Crítico"
}

RISK_ICONS = {
    "LOW": "🟢",
    "MEDIUM": "🔵",
    "HIGH": "🟠",
    "CRITICAL": "🔴",
}

# ==========================================================
# Histórico real de leituras (banco de dados)
# ==========================================================
#
# Ao contrário do dataset de treinamento (data/dataset_agroguardian
# .csv, usado apenas para as métricas/gráficos de análise do
# modelo, mais abaixo), a segmentação por equipamento/região/tipo
# de operação, a tendência de risco e os alertas são construídos a
# partir do histórico REAL de leituras, persistido na tabela
# sensor_readings pela opção "1 - Exibir leitura dos sensores" do
# menu (ver database/sensor_repository.py). O contexto de cada
# leitura (região/equipamento/operação) é definido no menu, opção
# "7 - Selecionar contexto operacional", antes da leitura ser
# salva.
#
# REGIONS/OPERATION_TYPES/EQUIPMENT_IDS vêm de src/config.py - a
# mesma fonte usada pelo menu para os seletores de contexto - para
# garantir que as opções mostradas nos filtros do dashboard sejam
# sempre as mesmas usadas para marcar uma leitura real.

REGIONS = OPERATIONAL_REGIONS


@st.cache_data(ttl=30)
def load_sensor_history(database_modified_time: float) -> pd.DataFrame:
    """
    Carrega o histórico real de leituras da tabela sensor_readings.

    ``database_modified_time`` participa apenas da chave de cache
    do Streamlit: como o arquivo .db muda de "modificado em" a cada
    leitura salva pelo menu, uma nova leitura feita enquanto o
    dashboard está aberto aparece automaticamente assim que a
    página for atualizada (F5), sem precisar reiniciar o Streamlit.
    O cache também expira sozinho a cada 30 segundos (``ttl=30``),
    como uma segunda camada de garantia.
    """

    return fetch_sensor_history()


# ==========================================================
# Alertas e recomendações
# ==========================================================
#
# Traduz o nível de risco em uma mensagem de alerta e em uma
# recomendação preventiva acionável, com critérios explícitos e
# interpretáveis, atendendo aos diferentes perfis de usuário
# (operador de máquinas, gestor de frota, técnico de manutenção e
# analista da seguradora) descritos no desafio.

RISK_ALERTS = {
    "LOW": {
        "message": "Condições operacionais dentro do esperado.",
        "recommendation": (
            "Nenhuma ação preventiva adicional é necessária no momento. "
            "Manter a rotina normal de monitoramento e inspeção do "
            "equipamento."
        ),
    },
    "MEDIUM": {
        "message": "Atenção: fatores de risco moderado identificados.",
        "recommendation": (
            "Reforçar a observação das condições do solo e da "
            "inclinação antes de iniciar novas operações. Reavaliar a "
            "leitura em um intervalo mais curto."
        ),
    },
    "HIGH": {
        "message": "Alerta: risco operacional elevado.",
        "recommendation": (
            "Reduzir a velocidade de operação, evitar áreas próximas a "
            "corpos d'água ou com inclinação acentuada, e notificar o "
            "gestor de frota antes de prosseguir."
        ),
    },
    "CRITICAL": {
        "message": "Alerta crítico: risco iminente de acidente/sinistro.",
        "recommendation": (
            "Interromper a operação do equipamento imediatamente, "
            "acionar a manutenção/gestor de frota e, se aplicável, "
            "registrar o evento para a análise da seguradora."
        ),
    },
}


def render_risk_alert(risk_key: str, sample_size: int) -> None:
    """Renderiza o bloco de alerta e recomendação para um nível de risco."""

    alert = RISK_ALERTS.get(risk_key, RISK_ALERTS["LOW"])
    color = RISK_COLORS.get(risk_key, PALETTE["blue_mid"])

    st.markdown(
        f"""
        <div class="metric-card" style="border-left: 5px solid {color};">
            <div style="margin-bottom:0.5rem;">{risk_badge(risk_key)}
            <span style="color:{PALETTE['text_muted']}; font-size:0.85rem;">
                (com base em {sample_size} registro(s) filtrado(s))
            </span></div>
            <div style="font-weight:600; margin-bottom:0.3rem;">
                {alert['message']}
            </div>
            <div style="color:{PALETTE['text_muted']};">
                💡 {alert['recommendation']}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ==========================================================
# Funções auxiliares de UI
# ==========================================================

def metric_card(label: str, value: str, icon: str = "📊", column=None) -> None:
    """Renderiza um card de métrica estilizado."""

    target = column if column is not None else st

    target.markdown(
        f"""
        <div class="metric-card">
            <div class="icon">{icon}</div>
            <div class="label">{label}</div>
            <div class="value">{value}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def section_title(icon: str, text: str) -> None:
    """Renderiza um cabeçalho de seção estilizado."""

    st.markdown(
        f"""<div class="section-title"><span>{icon}</span><span>{text}</span></div>""",
        unsafe_allow_html=True
    )


def risk_badge(risk_key: str) -> str:
    """Retorna o HTML de um badge colorido para um nível de risco."""

    color = RISK_COLORS.get(risk_key, PALETTE["blue_mid"])
    label = RISK_LABELS.get(risk_key, risk_key)
    icon = RISK_ICONS.get(risk_key, "")

    return (
        f'<span class="risk-badge" style="background:{color};">'
        f'{icon} {label}</span>'
    )


def style_fig(fig: go.Figure) -> go.Figure:
    """Aplica tema visual consistente (verde/azul, fundo transparente) a uma figura Plotly."""

    fig.update_layout(
        template=PLOTLY_TEMPLATE,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family="Inter, sans-serif",
            color=PALETTE["text_light"]
        ),
        title_font=dict(
            family="Poppins, sans-serif",
            size=18,
            color=PALETTE["text_light"]
        ),
        legend=dict(
            bgcolor="rgba(0,0,0,0)"
        ),
        margin=dict(t=60, l=10, r=10, b=10)
    )

    fig.update_xaxes(gridcolor="rgba(143,211,254,0.08)")
    fig.update_yaxes(gridcolor="rgba(143,211,254,0.08)")

    return fig


# ==========================================================
# Avaliação determinística dos sensores
# ==========================================================

def calculate_sensor_risk(
    soil_moisture: float,
    pitch: float,
    roll: float,
    water_distance: float
) -> dict:
    """
    Reproduz no dashboard as mesmas regras determinísticas
    utilizadas na aplicação embarcada para avaliar:

    - umidade do solo;
    - pitch;
    - roll;
    - distância do corpo d'água.

    Essa função é utilizada pelo simulador manual.
    """

    # ------------------------------------------------------
    # Umidade do solo
    # ------------------------------------------------------

    if soil_moisture > 85:
        soil_risk = "CRITICAL"

    elif soil_moisture > 70:
        soil_risk = "HIGH"

    elif soil_moisture > 50:
        soil_risk = "MEDIUM"

    else:
        soil_risk = "LOW"


    # ------------------------------------------------------
    # Pitch
    # ------------------------------------------------------

    absolute_pitch = abs(
        pitch
    )

    if absolute_pitch > 15:
        pitch_risk = "CRITICAL"

    elif absolute_pitch > 10:
        pitch_risk = "HIGH"

    elif absolute_pitch > 5:
        pitch_risk = "MEDIUM"

    else:
        pitch_risk = "LOW"


    # ------------------------------------------------------
    # Roll
    # ------------------------------------------------------

    absolute_roll = abs(
        roll
    )

    if absolute_roll > 15:
        roll_risk = "CRITICAL"

    elif absolute_roll > 10:
        roll_risk = "HIGH"

    elif absolute_roll > 5:
        roll_risk = "MEDIUM"

    else:
        roll_risk = "LOW"


    # ------------------------------------------------------
    # Distância do corpo d'água
    # ------------------------------------------------------

    if water_distance < 20:
        water_risk = "CRITICAL"

    elif water_distance < 50:
        water_risk = "HIGH"

    elif water_distance <= 100:
        water_risk = "MEDIUM"

    else:
        water_risk = "LOW"


    # ------------------------------------------------------
    # Risco operacional dos sensores
    # ------------------------------------------------------

    risks = [
        soil_risk,
        pitch_risk,
        roll_risk,
        water_risk
    ]

    # Qualquer condição crítica.
    if "CRITICAL" in risks:

        sensor_operational_risk = (
            "CRITICAL"
        )

    # Inclinação elevada próxima do corpo d'água.
    elif (
        water_risk == "HIGH"
        and (
            pitch_risk == "HIGH"
            or roll_risk == "HIGH"
        )
    ):

        sensor_operational_risk = (
            "CRITICAL"
        )

    # Solo muito úmido combinado com inclinação elevada.
    elif (
        soil_risk == "HIGH"
        and (
            pitch_risk == "HIGH"
            or roll_risk == "HIGH"
        )
    ):

        sensor_operational_risk = (
            "CRITICAL"
        )

    # Duas ou mais condições altas.
    elif risks.count("HIGH") >= 2:

        sensor_operational_risk = (
            "CRITICAL"
        )

    # Duas ou mais condições médias.
    elif risks.count("MEDIUM") >= 2:

        sensor_operational_risk = (
            "HIGH"
        )

    # Uma condição alta.
    elif "HIGH" in risks:

        sensor_operational_risk = (
            "HIGH"
        )

    # Uma condição média.
    elif "MEDIUM" in risks:

        sensor_operational_risk = (
            "MEDIUM"
        )

    else:

        sensor_operational_risk = (
            "LOW"
        )


    return {
        "soil_risk": soil_risk,
        "pitch_risk": pitch_risk,
        "roll_risk": roll_risk,
        "water_risk": water_risk,
        "sensor_operational_risk":
            sensor_operational_risk
    }


# ==========================================================
# Barra lateral
# ==========================================================

with st.sidebar:

    st.markdown(
        """
        <div style="text-align:center; padding: 0.6rem 0 1.2rem 0;">
            <div style="font-size: 2.6rem;">🌱</div>
            <div style="font-family:'Poppins', sans-serif; font-weight:700; font-size:1.25rem;">
                AgroGuardian AI
            </div>
            <div style="color:#9FBFB4; font-size:0.85rem;">
                Monitoramento inteligente de máquinas agrícolas
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("<hr class='section-divider'>", unsafe_allow_html=True)

    st.markdown("**Sobre o painel**")
    st.caption(
        "Combina regras determinísticas de segurança com um modelo "
        "de Machine Learning para estimar o risco operacional de "
        "máquinas agrícolas com base em sensores de solo, inclinação, "
        "proximidade da água e precipitação."
    )

    st.markdown("<hr class='section-divider'>", unsafe_allow_html=True)

    st.markdown("**Legenda de risco**")

    for risk_key in RISK_ORDER:
        st.markdown(risk_badge(risk_key), unsafe_allow_html=True)
        st.write("")


# ==========================================================
# Cabeçalho
# ==========================================================

st.markdown(
    """
    <div class="agro-hero">
        <h1>🌱 AgroGuardian AI</h1>
        <p>Inteligência preditiva para risco operacional de máquinas agrícolas</p>
    </div>
    """,
    unsafe_allow_html=True
)


# ==========================================================
# Painel Operacional (dados reais do banco de dados)
# ==========================================================
#
# Todo o conteúdo analítico do dashboard (métricas, os 4 gráficos,
# a tendência de risco e os alertas/recomendações) é construído a
# partir do histórico REAL de leituras, persistido na tabela
# sensor_readings pela opção "1 - Exibir leitura dos sensores" do
# menu (ver database/sensor_repository.py). O dataset de
# treinamento (data/dataset_agroguardian.csv) segue existindo e é
# usado para treinar o modelo (opção '3' do menu), mas não alimenta
# mais nenhuma tela do dashboard - o dashboard reflete somente o
# que a aplicação efetivamente coletou e processou.
#
# predicted_risk, predictive_risk_score e operational_risk já
# vêm prontos de cada leitura (calculados no momento em que ela foi
# salva pelo menu - ver menu.py/show_sensor_readings), então não é
# necessário rodar o modelo de novo aqui: os gráficos simplesmente
# exibem o que já está persistido.

section_title("🗄️", "Painel Operacional (Dados Reais do Banco de Dados)")

database_modified_time = (
    DATABASE_PATH.stat().st_mtime
    if DATABASE_PATH.exists()
    else 0.0
)

try:

    sensor_history = load_sensor_history(database_modified_time)

    log_event(
        "dashboard_historico_bd_carregado",
        status="OK",
        registros=len(sensor_history),
    )

except DatabaseError as error:

    log_event(
        "dashboard_historico_bd_carregado", status="ERRO", motivo=str(error)
    )

    st.error(
        f"Não foi possível conectar ao banco de dados: {error}"
    )

    sensor_history = pd.DataFrame()

except Exception as error:

    logger.exception(
        "Erro inesperado ao ler o histórico do banco de dados no "
        "dashboard."
    )

    st.error(
        "Não foi possível ler o histórico do banco de dados. O "
        "detalhe técnico foi registrado em logs/app.log."
    )

    sensor_history = pd.DataFrame()


if not sensor_history.empty:
    # A maior inclinação absoluta (Pitch ou Roll) - usada no
    # gráfico 3 e na matriz de correlação - não é uma coluna do
    # banco; é calculada aqui a partir de pitch/roll, do mesmo jeito
    # que o prediction_service calculava para o dataset de CSV.
    sensor_history["absolute_inclination"] = (
        sensor_history[["pitch", "roll"]].abs().max(axis=1)
    )


# ----------------------------------------------------------
# Status da conexão
# ----------------------------------------------------------

status_col1, status_col2, status_col3 = st.columns(3)

with status_col1:
    metric_card(
        "Status da conexão",
        "🟢 Conectado" if DATABASE_PATH.exists() else "🔴 Não encontrado",
        "🔌",
    )

with status_col2:
    metric_card(
        "Arquivo do banco",
        DATABASE_PATH.name,
        "🗄️",
    )

with status_col3:
    metric_card(
        "Leituras reais persistidas",
        str(len(sensor_history)),
        "📥",
    )

st.caption(f"Caminho completo: `{DATABASE_PATH}`")

st.markdown("<hr class='section-divider'>", unsafe_allow_html=True)


if sensor_history.empty:

    st.info(
        "Ainda não há leituras reais persistidas no banco de dados. "
        "No menu, execute a opção '4 - Preparar Banco de Dados' "
        "(caso ainda não tenha rodado) e, em seguida, '1 - Exibir "
        "leitura dos sensores' (com o Wokwi conectado) para gerar o "
        "histórico real exibido aqui - métricas, gráficos, tendência "
        "e alertas. Enquanto isso, o Simulador de Cenário mais abaixo "
        "já pode ser usado normalmente."
    )

else:

    # ------------------------------------------------------
    # Filtros de segmentação (equipamento / região / operação)
    # ------------------------------------------------------
    #
    # Aplicados uma única vez aqui em cima: a partir daqui, TODO o
    # conteúdo do dashboard (métricas, os 4 gráficos, a tendência e
    # os alertas) reflete apenas o recorte selecionado.

    st.caption(
        "Selecione uma região, tipo de operação e/ou equipamento "
        "para focar todo o painel abaixo (métricas, gráficos, "
        "tendência e alertas) nesse recorte das leituras reais "
        "salvas pelo menu."
    )

    filter_col1, filter_col2, filter_col3 = st.columns(3)

    with filter_col1:
        region_options = ["Todas as regiões"] + sorted(
            set(OPERATIONAL_REGIONS) | set(sensor_history["region"].unique())
        )

        selected_region = st.selectbox(
            "🗺️ Região",
            options=region_options,
        )

    with filter_col2:
        operation_options = ["Todos os tipos"] + sorted(
            set(OPERATION_TYPES)
            | set(sensor_history["operation_type"].unique())
        )

        selected_operation_type = st.selectbox(
            "🚜 Tipo de operação",
            options=operation_options,
        )

    with filter_col3:
        equipment_options = ["Todos os equipamentos"] + sorted(
            set(EQUIPMENT_IDS)
            | set(sensor_history["equipment_id"].unique())
        )

        selected_equipment = st.selectbox(
            "🛠️ Equipamento",
            options=equipment_options,
        )

    filtered_history = sensor_history.copy()

    if selected_region != "Todas as regiões":
        filtered_history = filtered_history[
            filtered_history["region"] == selected_region
        ]

    if selected_operation_type != "Todos os tipos":
        filtered_history = filtered_history[
            filtered_history["operation_type"] == selected_operation_type
        ]

    if selected_equipment != "Todos os equipamentos":
        filtered_history = filtered_history[
            filtered_history["equipment_id"] == selected_equipment
        ]

    st.markdown("<hr class='section-divider'>", unsafe_allow_html=True)

    if filtered_history.empty:

        st.warning(
            "Nenhuma leitura real encontrada para a combinação de "
            "filtros selecionada. Ajuste os filtros acima ou registre "
            "novas leituras pela opção '1' do menu com esse contexto."
        )

    else:

        # ----------------------------------------------------
        # Métricas principais
        # ----------------------------------------------------

        total_records = len(filtered_history)

        average_score = filtered_history["predictive_risk_score"].mean()

        high_critical_count = (
            filtered_history["predicted_risk"]
            .isin(["HIGH", "CRITICAL"])
            .sum()
        )

        high_critical_percentage = high_critical_count / total_records * 100

        # operational_risk (regra determinística) e predicted_risk
        # (modelo de ML) já vêm calculados e persistidos desde o
        # momento da leitura (menu.py/show_sensor_readings).
        if "operational_risk" in filtered_history.columns:

            agreement_percentage = (
                (
                    filtered_history["operational_risk"]
                    == filtered_history["predicted_risk"]
                ).mean()
                * 100
            )

        else:

            agreement_percentage = None

        metrics_col1, metrics_col2, metrics_col3, metrics_col4 = st.columns(4)

        metric_card(
            "Leituras no recorte", f"{total_records:,}", "🗂️", metrics_col1
        )
        metric_card(
            "Score médio", f"{average_score:.2f}/100", "⚖️", metrics_col2
        )
        metric_card(
            "Risco Alto/Crítico",
            f"{high_critical_percentage:.2f}%",
            "⚠️",
            metrics_col3,
        )

        if agreement_percentage is not None:
            metric_card(
                "Concordância ML x Regras",
                f"{agreement_percentage:.2f}%",
                "🤝",
                metrics_col4,
            )
        else:
            metric_card("Concordância ML x Regras", "N/D", "🤝", metrics_col4)

        st.markdown("<hr class='section-divider'>", unsafe_allow_html=True)

        # ----------------------------------------------------
        # Gráfico 1 - Distribuição dos níveis de risco
        # ----------------------------------------------------

        section_title("📊", "Distribuição dos Níveis de Risco")

        risk_distribution = (
            filtered_history["predicted_risk"]
            .value_counts()
            .reindex(RISK_ORDER, fill_value=0)
            .reset_index()
        )

        risk_distribution.columns = ["Risco", "Quantidade"]
        risk_distribution["RiscoChave"] = RISK_ORDER
        risk_distribution["Risco"] = risk_distribution["Risco"].map(
            RISK_LABELS
        )

        st.markdown('<div class="chart-panel">', unsafe_allow_html=True)

        bar_chart = px.bar(
            risk_distribution,
            x="Risco",
            y="Quantidade",
            text="Quantidade",
            color="RiscoChave",
            color_discrete_map=RISK_COLORS,
            title="Distribuição das Classificações (leituras reais)",
            labels={
                "Risco": "Nível de risco",
                "Quantidade": "Quantidade de leituras",
            },
        )

        bar_chart.update_traces(marker_line_width=0, textposition="outside")
        bar_chart.update_layout(showlegend=False)
        bar_chart = style_fig(bar_chart)

        st.plotly_chart(bar_chart, use_container_width=True)

        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown("<hr class='section-divider'>", unsafe_allow_html=True)

        # ----------------------------------------------------
        # Gráfico 2 - Histograma do score preditivo
        # ----------------------------------------------------

        section_title("📉", "Distribuição do Score Preditivo")

        st.markdown('<div class="chart-panel">', unsafe_allow_html=True)

        histogram = px.histogram(
            filtered_history,
            x="predictive_risk_score",
            nbins=20,
            title="Distribuição dos Scores de Risco (leituras reais)",
            labels={"predictive_risk_score": "Score preditivo"},
            color_discrete_sequence=[PALETTE["blue_mid"]],
        )

        histogram.update_traces(marker_line_width=0)

        histogram.update_layout(
            xaxis_title="Score preditivo",
            yaxis_title="Quantidade de leituras",
        )

        histogram = style_fig(histogram)

        st.plotly_chart(histogram, use_container_width=True)

        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown("<hr class='section-divider'>", unsafe_allow_html=True)

        # ----------------------------------------------------
        # Gráfico 3 - Umidade do solo x inclinação absoluta
        # ----------------------------------------------------

        section_title("🧭", "Umidade do Solo x Inclinação")

        st.markdown('<div class="chart-panel">', unsafe_allow_html=True)

        scatter = px.scatter(
            filtered_history,
            x="soil_moisture",
            y="absolute_inclination",
            color="predicted_risk",
            color_discrete_map=RISK_COLORS,
            hover_data=[
                "pitch",
                "roll",
                "water_distance",
                "precipitation_mm",
                "predictive_risk_score",
                "region",
                "equipment_id",
            ],
            title="Relação entre Umidade e Inclinação (leituras reais)",
            labels={
                "soil_moisture": "Umidade do solo (%)",
                "absolute_inclination": "Maior inclinação absoluta (°)",
                "predicted_risk": "Risco previsto",
                "pitch": "Pitch (°)",
                "roll": "Roll (°)",
                "water_distance": "Distância da água (m)",
                "precipitation_mm": "Precipitação (mm)",
                "predictive_risk_score": "Score preditivo",
            },
        )

        scatter.update_traces(
            marker=dict(size=9, opacity=0.85, line=dict(width=0))
        )
        scatter = style_fig(scatter)

        st.plotly_chart(scatter, use_container_width=True)

        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown("<hr class='section-divider'>", unsafe_allow_html=True)

        # ----------------------------------------------------
        # Gráfico 4 - Heatmap de correlação
        # ----------------------------------------------------

        section_title("🔗", "Correlação das Variáveis")

        correlation_columns = [
            "soil_moisture",
            "pitch",
            "roll",
            "water_distance",
            "precipitation_mm",
            "absolute_inclination",
            "predictive_risk_score",
        ]

        correlation_matrix = filtered_history[correlation_columns].corr()

        correlation_labels = {
            "soil_moisture": "Umidade",
            "pitch": "Pitch",
            "roll": "Roll",
            "water_distance": "Distância Água",
            "precipitation_mm": "Precipitação",
            "absolute_inclination": "Inclinação",
            "predictive_risk_score": "Score",
        }

        correlation_matrix = correlation_matrix.rename(
            index=correlation_labels, columns=correlation_labels
        )

        st.markdown('<div class="chart-panel">', unsafe_allow_html=True)

        heatmap = px.imshow(
            correlation_matrix,
            text_auto=".2f",
            aspect="auto",
            color_continuous_scale=GREEN_BLUE_SCALE,
            title="Mapa de Correlação das Variáveis (leituras reais)",
        )

        heatmap = style_fig(heatmap)

        st.plotly_chart(heatmap, use_container_width=True)

        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown("<hr class='section-divider'>", unsafe_allow_html=True)

        # ----------------------------------------------------
        # Histórico e Tendência de Risco
        # ----------------------------------------------------

        section_title("📈", "Histórico e Tendência de Risco")

        trend_dimension_label = st.radio(
            "Segmentar tendência por:",
            options=["Região", "Tipo de operação", "Equipamento"],
            horizontal=True,
        )

        TREND_DIMENSION_COLUMNS = {
            "Região": "region",
            "Tipo de operação": "operation_type",
            "Equipamento": "equipment_id",
        }

        trend_dimension_column = TREND_DIMENSION_COLUMNS[trend_dimension_label]

        # Agrega por dia + dimensão selecionada para suavizar a série
        # e manter o gráfico legível mesmo com muitas leituras.
        trend_dataframe = filtered_history.copy()
        trend_dataframe["dia"] = trend_dataframe["created_at"].dt.floor("D")

        trend_aggregated = (
            trend_dataframe.groupby(["dia", trend_dimension_column])[
                "predictive_risk_score"
            ]
            .mean()
            .reset_index()
        )

        st.markdown('<div class="chart-panel">', unsafe_allow_html=True)

        trend_chart = px.line(
            trend_aggregated,
            x="dia",
            y="predictive_risk_score",
            color=trend_dimension_column,
            markers=True,
            title=(
                f"Tendência do Score Preditivo por {trend_dimension_label} "
                "(média diária - leituras reais)"
            ),
            labels={
                "dia": "Data",
                "predictive_risk_score": "Score preditivo médio",
                trend_dimension_column: trend_dimension_label,
            },
        )

        trend_chart.update_traces(line=dict(width=2))
        trend_chart = style_fig(trend_chart)

        st.plotly_chart(trend_chart, use_container_width=True)

        st.markdown('</div>', unsafe_allow_html=True)

        st.caption(
            "⏱️ Cada ponto é uma leitura real, feita pela opção "
            "'1 - Exibir leitura dos sensores' do menu e persistida "
            "com data/hora real (created_at) na tabela "
            "sensor_readings do banco de dados."
        )

        st.markdown("<hr class='section-divider'>", unsafe_allow_html=True)

        # ----------------------------------------------------
        # Alertas e Recomendações
        # ----------------------------------------------------

        section_title("🚨", "Alertas e Recomendações")

        current_risk_distribution = (
            filtered_history["predicted_risk"].value_counts()
        )

        # Nível de risco predominante no recorte filtrado - usado
        # como "situação atual" para fins do alerta.
        prevailing_risk = current_risk_distribution.idxmax()

        alert_col, recent_col = st.columns([2, 1])

        with alert_col:
            render_risk_alert(prevailing_risk, len(filtered_history))

        with recent_col:
            most_recent_record = filtered_history.sort_values(
                "created_at", ascending=False
            ).iloc[0]

            metric_card(
                "Leitura real mais recente do recorte",
                f"{risk_badge(most_recent_record['predicted_risk'])}",
                "🕒",
            )

            st.caption(
                most_recent_record["created_at"].strftime("%d/%m/%Y %H:%M")
                + f" • {most_recent_record['region']} • "
                f"{most_recent_record['equipment_id']}"
            )

        st.markdown("<hr class='section-divider'>", unsafe_allow_html=True)

        # ----------------------------------------------------
        # Visualização dos dados processados
        # ----------------------------------------------------

        with st.expander("📋 Visualizar leituras reais (banco de dados)"):

            st.dataframe(filtered_history, use_container_width=True)




# ==========================================================
# Simulador de cenário
# ==========================================================

st.markdown("<hr class='section-divider'>", unsafe_allow_html=True)

section_title("🎛️", "Simulador de Cenário")

st.write(
    "Informe as condições operacionais para analisar "
    "o risco pelas regras determinísticas e realizar "
    "uma previsão utilizando o modelo de Machine Learning."
)


# ==========================================================
# Entradas do simulador
# ==========================================================

col1, col2, col3 = (
    st.columns(3)
)


with col1:

    soil_moisture = st.slider(
        "💧 Umidade do Solo (%)",
        min_value=0.0,
        max_value=100.0,
        value=50.0,
        step=1.0
    )


with col2:

    pitch = st.slider(
        "↕️ Pitch (°)",
        min_value=-40.0,
        max_value=40.0,
        value=0.0,
        step=1.0
    )


with col3:

    roll = st.slider(
        "↔️ Roll (°)",
        min_value=-40.0,
        max_value=40.0,
        value=0.0,
        step=1.0
    )


col4, col5 = (
    st.columns(2)
)


with col4:

    water_distance = st.slider(
        "🌊 Distância do Corpo d'Água (m)",
        min_value=0.0,
        max_value=1000.0,
        value=300.0,
        step=10.0
    )


with col5:

    precipitation_mm = st.slider(
        "🌧️ Precipitação Acumulada (mm)",
        min_value=0.0,
        max_value=60.0,
        value=20.0,
        step=1.0
    )


st.write("")


# ==========================================================
# Análise do cenário
# ==========================================================

if st.button(
    "🔍 Analisar Risco"
):

    # ------------------------------------------------------
    # Riscos provenientes dos sensores
    # ------------------------------------------------------

    sensor_risks = (
        calculate_sensor_risk(
            soil_moisture=
                soil_moisture,
            pitch=
                pitch,
            roll=
                roll,
            water_distance=
                water_distance
        )
    )


    # ------------------------------------------------------
    # Risco da precipitação
    # ------------------------------------------------------

    precipitation_risk = (
        evaluate_precipitation_risk(
            precipitation_mm
        )
    )


    # ------------------------------------------------------
    # Risco operacional determinístico
    # ------------------------------------------------------

    operational_risk = (
        evaluate_operational_risk(
            sensor_operational_risk=
                sensor_risks[
                    "sensor_operational_risk"
                ],
            precipitation_risk=
                precipitation_risk,
            soil_risk=
                sensor_risks[
                    "soil_risk"
                ],
            pitch_risk=
                sensor_risks[
                    "pitch_risk"
                ],
            roll_risk=
                sensor_risks[
                    "roll_risk"
                ],
            water_risk=
                sensor_risks[
                    "water_risk"
                ]
        )
    )


    # ------------------------------------------------------
    # Cenário utilizado pelo modelo preditivo
    # ------------------------------------------------------

    scenario = {
        "soil_moisture":
            soil_moisture,
        "pitch":
            pitch,
        "roll":
            roll,
        "water_distance":
            water_distance,
        "precipitation_mm":
            precipitation_mm
    }


    # ------------------------------------------------------
    # Previsão Machine Learning
    # ------------------------------------------------------
    #
    # Envolvida em try/except para que um problema no modelo (por
    # exemplo, o arquivo do modelo ter sido removido durante a
    # sessão) mostre uma mensagem clara em vez de um traceback bruto,
    # sem derrubar o restante do dashboard.

    try:

        prediction = (
            get_prediction(
                scenario
            )
        )

    except (DataValidationError, ModelPredictionError) as error:

        log_event(
            "dashboard_simulador", status="ERRO", motivo=str(error)
        )

        st.error(
            f"Não foi possível gerar a previsão para este cenário: "
            f"{error}"
        )

        st.stop()

    except Exception as error:

        logger.exception(
            "Erro inesperado no simulador de cenário do dashboard."
        )

        st.error(
            "Ocorreu um erro inesperado ao analisar o cenário. "
            "O detalhe técnico foi registrado em logs/app.log."
        )

        st.stop()

    log_event(
        "dashboard_simulador",
        status="OK",
        predicted_risk=prediction["predicted_risk"],
        predictive_risk_score=prediction["predictive_risk_score"],
    )


    predicted_risk = (
        prediction[
            "predicted_risk"
        ]
    )


    predictive_score = (
        prediction[
            "predictive_risk_score"
        ]
    )


    probabilities = (
        prediction[
            "risk_probabilities"
        ]
    )


    # ======================================================
    # Resultado da análise
    # ======================================================

    st.markdown("<hr class='section-divider'>", unsafe_allow_html=True)

    section_title("✅", "Resultado da Análise")


    result_col1, result_col2, result_col3 = (
        st.columns(3)
    )

    with result_col1:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="label">Risco pelas Regras</div>
                <div style="margin-top:0.4rem;">{risk_badge(operational_risk)}</div>
            </div>
            """,
            unsafe_allow_html=True
        )

    with result_col2:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="label">Risco Previsto pelo ML</div>
                <div style="margin-top:0.4rem;">{risk_badge(predicted_risk)}</div>
            </div>
            """,
            unsafe_allow_html=True
        )

    with result_col3:
        metric_card(
            "Score Preditivo",
            f"{predictive_score:.2f}/100",
            "🎯",
            result_col3
        )


    # ======================================================
    # Avaliação dos fatores
    # ======================================================

    st.write("")
    section_title("🧪", "Avaliação dos Fatores")


    factor_dataframe = pd.DataFrame({
        "Fator": [
            "Umidade do solo",
            "Pitch",
            "Roll",
            "Corpo d'água",
            "Precipitação"
        ],

        "Risco": [
            RISK_LABELS.get(
                sensor_risks[
                    "soil_risk"
                ]
            ),

            RISK_LABELS.get(
                sensor_risks[
                    "pitch_risk"
                ]
            ),

            RISK_LABELS.get(
                sensor_risks[
                    "roll_risk"
                ]
            ),

            RISK_LABELS.get(
                sensor_risks[
                    "water_risk"
                ]
            ),

            RISK_LABELS.get(
                precipitation_risk
            )
        ]
    })


    st.dataframe(
        factor_dataframe,
        use_container_width=True,
        hide_index=True
    )


    # ======================================================
    # Probabilidades do modelo
    # ======================================================

    st.write("")
    section_title("📐", "Probabilidades do Modelo")


    probabilities_dataframe = (
        pd.DataFrame({
            "Risco": [
                RISK_LABELS[
                    risk
                ]
                for risk
                in RISK_ORDER
            ],

            "RiscoChave": RISK_ORDER,

            "Probabilidade": [
                (
                    probabilities.get(
                        risk,
                        0.0
                    )
                    * 100
                )
                for risk
                in RISK_ORDER
            ]
        })
    )


    st.markdown('<div class="chart-panel">', unsafe_allow_html=True)

    probability_chart = px.bar(
        probabilities_dataframe,
        x="Risco",
        y="Probabilidade",
        text_auto=".1f",
        color="RiscoChave",
        color_discrete_map=RISK_COLORS,
        title=(
            "Probabilidade por Nível "
            "de Risco"
        ),
        labels={
            "Risco":
                "Nível de risco",
            "Probabilidade":
                "Probabilidade (%)"
        }
    )

    probability_chart.update_traces(marker_line_width=0, textposition="outside")
    probability_chart.update_layout(showlegend=False)
    probability_chart = style_fig(probability_chart)

    st.plotly_chart(
        probability_chart,
        use_container_width=True
    )

    st.markdown('</div>', unsafe_allow_html=True)


# ==========================================================
# Rastreabilidade (logs)
# ==========================================================
#
# Reaproveita logs/app.log (ver src/logger.py) para que o usuário
# do dashboard também consiga auditar entradas, saídas e decisões
# do sistema, sem precisar acessar o arquivo diretamente - o mesmo
# recurso disponível na opção '6 - Visualizar logs' do menu.

st.markdown("<hr class='section-divider'>", unsafe_allow_html=True)

with st.expander("🧾 Rastreabilidade - últimos registros de log"):

    log_lines = read_recent_log_lines(limit=50)

    if log_lines:
        st.code("\n".join(log_lines), language="log")
    else:
        st.caption("Nenhum registro de log encontrado ainda.")


# ==========================================================
# Rodapé
# ==========================================================

st.markdown(
    """
    <div class="agro-footer">
        🌱 AgroGuardian AI • Análise de Risco Operacional para Máquinas Agrícolas
    </div>
    """,
    unsafe_allow_html=True
)