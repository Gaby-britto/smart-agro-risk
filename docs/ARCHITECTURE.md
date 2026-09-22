# Arquitetura Final - AgroGuardian AI (Sprint 4)

Este documento consolida a arquitetura de ponta a ponta do **AgroGuardian AI**
ao final da Sprint 4 do Challenge Sompo Seguros, refletindo a solução
efetivamente entregue: coleta de dados, validação/limpeza, análise de risco,
Machine Learning, persistência e apresentação dos resultados.

Para o histórico das arquiteturas de cada Sprint anterior, consulte as
seções correspondentes no [README](../README.md).

## Diagrama de fluxo (entrada → banco → modelo → saída)

```mermaid
flowchart TD

    subgraph ENTRADA["📡 Entrada de dados"]
        ESP32["ESP32 / Sensores\n(simulados no Wokwi)"]
        API["API Climática\nOpen-Meteo"]
    end

    subgraph BACKEND["🐍 Backend Python (src/)"]
        SERIAL["serial_sensor_reader.py\nparse_line()\n· rejeita leitura incompleta\n· rejeita NaN/Infinito"]
        WEATHER["weather_data_service.py\n· fallback seguro (0.0 mm)\n· clipa valores implausíveis"]
        VALID["validation.py\n· ranges físicos plausíveis\n· enum de risco\n· limpeza de duplicidade/ausentes"]
        RISK["risk_service.py\nregras determinísticas\nLOW / MEDIUM / HIGH / CRITICAL"]
        ML["ml/prediction_service.py\npipeline scikit-learn\n(imputação + padronização + RandomForest)"]
        CONFIG[("config.py\n.env")]
        EXC[("exceptions.py\nAgroGuardianError")]
    end

    subgraph PERSIST["💾 Persistência"]
        DB[("SQLite\ndatabase/agroguardian.db\n(permissão restrita, PRAGMA FK)")]
        JSON[("data/sensor_readings.json\núltimo snapshot")]
        LOG[("logs/app.log\ntrilha de auditoria")]
    end

    subgraph SAIDA["📊 Apresentação"]
        MENU["Menu CLI\n(src/menu.py)"]
        DASH["Dashboard Streamlit\n(dashboard/app.py)"]
    end

    subgraph PERSONAS["👥 Personas"]
        OP["Operador de Máquinas"]
        GESTOR["Gestor de Frota"]
        TEC["Técnico de Manutenção"]
        SEG["Analista da Seguradora"]
    end

    ESP32 -->|linha Serial\nchave=valor| SERIAL
    API --> WEATHER
    SERIAL --> VALID
    WEATHER --> VALID
    VALID --> RISK
    RISK --> ML
    CONFIG -.->|parâmetros| SERIAL
    CONFIG -.->|parâmetros| WEATHER
    CONFIG -.->|caminho do banco| DB
    EXC -.->|erros tipados| MENU
    EXC -.->|erros tipados| DASH

    ML --> DB
    ML --> JSON
    SERIAL -.->|eventos/erros| LOG
    WEATHER -.->|eventos/erros| LOG
    VALID -.->|ajustes/descartes| LOG
    DB -.->|eventos/erros| LOG

    DB --> MENU
    JSON --> MENU
    DB --> DASH

    MENU --> OP
    MENU --> TEC
    DASH --> GESTOR
    DASH --> SEG
    DASH --> OP
```

## Camadas e responsabilidades

**Entrada de dados.** O ESP32 (simulado no Wokwi) envia, via Serial
(RFC2217), uma leitura por ciclo contendo as variáveis primárias (umidade
do solo, pitch, roll, distância do corpo d'água) e uma primeira avaliação
de risco calculada localmente na placa. A API pública Open-Meteo
complementa a leitura com a precipitação acumulada do dia.

**Validação e limpeza (`src/validation.py`, novo na Sprint 4).** Nenhum
dado passa direto da entrada para as regras de negócio. Leituras
individuais têm seus valores numéricos conferidos contra limites
fisicamente plausíveis (ex.: umidade do solo entre 0% e 100%) e ajustados
(clipados) quando necessário, com o ocorrido registrado em log; valores
não numéricos, `NaN` ou infinitos são rejeitados já em `parse_line()`.
Arquivos em lote (dataset de treino, upload de CSV no dashboard) passam
por `clean_dataframe()`, que remove duplicidades, converte valores
inconsistentes em ausentes (tratados depois pelo `SimpleImputer` do
pipeline de ML) e descarta apenas linhas totalmente vazias. Essa camada é
o que garante que "o sistema não quebre mesmo diante de uma entrada
inesperada", conforme exigido pelos requisitos técnicos da Sprint.

**Configuração (`src/config.py`, novo na Sprint 4).** Centraliza a leitura
de variáveis de ambiente (arquivo `.env`, nunca versionado - ver
`.env.example`) para o caminho do banco, as coordenadas da API climática e
os parâmetros da comunicação Serial, com valores padrão compatíveis com o
comportamento das Sprints anteriores.

**Regras de risco (`src/risk/risk_service.py`).** Aplica regras
determinísticas e auditáveis (thresholds e combinações de fatores) para
compor o risco operacional final a partir do risco calculado pelo ESP32 e
da precipitação.

**Machine Learning (`src/ml/prediction_service.py`, `src/model.py`).** Um
pipeline scikit-learn (imputação por mediana + padronização +
RandomForestClassifier) gera a classificação de risco prevista, o score
preditivo (0-100) e as probabilidades por classe. O treinamento
(`src/model.py`) agora também aplica a limpeza de dados descrita acima
antes de ajustar o modelo, e descarta registros com rótulo de risco fora
do conjunto válido.

**Persistência (`database/`, `src/database_setup.py`).** Cada snapshot
operacional completo (sensores + clima + riscos + previsão) é validado por
`validate_sensor_reading()` e gravado no SQLite. O arquivo do banco tem
permissão de leitura/escrita restrita ao usuário do processo, chaves
estrangeiras habilitadas via `PRAGMA foreign_keys` e não é mais versionado
no Git (ver seção de segurança do README).

**Erros tipados (`src/exceptions.py`, novo na Sprint 4).** Uma hierarquia
de exceções (`DataValidationError`, `SensorReadingError`, `DatabaseError`,
`ModelPredictionError`) substitui tracebacks genéricos por mensagens
específicas, exibidas tanto pelo menu quanto pelo dashboard.

**Rastreabilidade (`logs/app.log`).** Todas as camadas acima registram
eventos relevantes e erros no log da aplicação, sustentando a auditoria e
a explicabilidade do score de risco exigidas pelo Challenge.

**Apresentação.** O menu de linha de comando permite operar o fluxo
completo (leitura, geração de dataset, treinamento, setup do banco,
dashboard). O dashboard Streamlit apresenta o histórico de cenários,
tendências e recomendações para os quatro perfis de usuário do produto:
operador de máquinas, gestor de frota, técnico de manutenção e analista da
seguradora.

## Tratamento de falhas (visão resumida)

| Situação | Camada responsável | Comportamento |
|---|---|---|
| Leitura Serial incompleta/corrompida (inclui NaN/Infinito) | `serial_sensor_reader.parse_line` | Descarta a leitura e aguarda a próxima, sem interromper o sistema |
| ESP32/Wokwi fora do ar | `serial_sensor_reader.read_sensor_data` | Levanta `SensorReadingError` com mensagem clara, exibida no menu |
| API climática indisponível ou com valor implausível | `weather_data_service.get_precipitation_mm` | Usa 0.0 mm (ou clipa ao limite plausível) e registra o ocorrido no log |
| Valor de sensor fora do intervalo físico plausível | `validation.clamp_numeric_field` | Ajusta (clipa) o valor e registra um aviso no log |
| Rótulo de risco desconhecido | `validation.validate_risk_label` | Levanta `DataValidationError`, impedindo a gravação de dado corrompido |
| CSV em lote com duplicidades/valores ausentes/inconsistentes | `validation.clean_dataframe` | Limpa automaticamente e informa um relatório de limpeza |
| Falha ao gravar no banco de dados | `sensor_repository.save_sensor_record` | Levanta `DatabaseError` com a causa original, exibida ao usuário |
| Modelo de ML não treinado | `prediction_service.load_model` | Levanta `ModelPredictionError` orientando a treinar o modelo pelo menu |

## Consumidores da solução

- **Operador de máquinas:** acompanha o risco operacional em tempo real
  (menu) e recebe alertas imediatos de condições críticas.
- **Gestor de frota:** utiliza o dashboard para visualizar tendências de
  risco entre diferentes cenários operacionais.
- **Técnico de manutenção:** usa os alertas e o histórico para priorizar
  inspeções preventivas.
- **Analista da seguradora:** consulta o score preditivo e as
  probabilidades por classe como insumo para a análise de risco do
  contrato.
