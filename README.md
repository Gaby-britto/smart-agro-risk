# 🌱 AgroGuardian AI  
### Inteligência preditiva e preventiva para operações agrícolas
### Transformando decisões agrícolas reativas em inteligência preditiva baseada em dados
---
## Sumário

- [ Sprint 1](#sprint-1)
- [ Sprint 2](#sprint-2)
- [ Sprint 3](#sprint-3)
- [ Sprint 4](#sprint-4)

---

#  Sprint 1
##  Descrição do Projeto

O **AgroGuardian AI** é uma solução baseada em dados e Inteligência Artificial que tem como objetivo **identificar, prever e reduzir riscos operacionais e ambientais no uso de equipamentos agrícolas**.

Diferente de abordagens tradicionais reativas, o sistema atua de forma **proativa**, antecipando problemas e auxiliando na tomada de decisão antes que prejuízos ocorram.

---

##  Problema

O uso de equipamentos agrícolas envolve diversos riscos operacionais e ambientais, como:

- Atolamentos  
- Falhas mecânicas  
- Danos causados por condições climáticas  
- Acidentes durante operação  

Grande parte das decisões ainda são tomadas de forma **reativa**, apenas após o problema acontecer, o que gera:

- Altos custos  
- Perda de equipamentos  
- Baixa eficiência operacional

Além disso, situações reais evidenciam o problema: imagine um operador realizando a colheita após um período de chuva intensa, em uma área próxima a um rio. Sem análise prévia, o solo pode estar instável, aumentando significativamente o risco de atolamento, falhas mecânicas e prejuízos financeiros. 

Esse cenário demonstra a necessidade de transformar decisões reativas em decisões preditivas, baseadas em dados.

---

##  Solução Proposta

O AgroGuardian AI propõe um sistema inteligente capaz de:

-  Integrar dados ambientais e operacionais  
-  Utilizar Inteligência Artificial para prever riscos  
-  Gerar alertas preventivos  
-  Simular cenários antes da execução  
-  Exibir um mapa de risco interativo  

---

##  Diferenciais

- Predição + recomendação (não apenas alerta)  
- Simulação de cenários (“e se?”)  
- Score de risco inteligente  
- Visão estratégica para seguradoras  
- Possibilidade de evolução para automação  

---

##  Personas

### Operador de Máquinas
- Necessidade: tomar decisões rápidas e seguras durante a operação  
- Dor: risco de acidentes, falhas e perda de produtividade  
- Solução: alertas em tempo real e recomendações preventivas  

### Gestor Agrícola
- Necessidade: planejamento estratégico e controle operacional  
- Dor: altos custos com falhas e baixa previsibilidade  
- Solução: dashboard com análise de risco e apoio à tomada de decisão  

### Seguradora
- Necessidade: reduzir sinistros e prever riscos dos clientes  
- Dor: dificuldade em antecipar eventos de alto custo  
- Solução: score de risco inteligente e análise preditiva  

---

##  User Stories

- Como operador, quero receber alertas de risco em tempo real para evitar acidentes.  
- Como gestor, quero visualizar dados e mapas de risco para planejar operações.  
- Como seguradora, quero analisar o risco dos clientes para reduzir sinistros.  

---

##  Estrutura de Dados

### Variáveis Ambientais
- Volume de chuva (mm)  
- Tipo de solo  
- Umidade do solo (%)  
- Proximidade de água (m)  

### Variáveis Operacionais
- Tipo de operação  
- Velocidade da máquina  
- Carga transportada  

### Variáveis Comportamentais (Diferencial)
- Histórico do operador  
- Frequência de incidentes  
- Padrão de uso  

---

##  Descrição dos Dados

Os dados utilizados serão simulados e organizados em formato tabular.

Cada variável representa um fator de risco relevante:

- **Chuva**: influencia na umidade e risco de atolamento  
- **Solo**: impacta a estabilidade do terreno  
- **Umidade**: indica saturação do solo  
- **Distância da água**: risco de alagamento  
- **Histórico**: indica recorrência de problemas  

---

##  Exemplo de Dataset

| Chuva | Solo     | Umidade | Distância | Operação   | Histórico | Risco |
|------|----------|--------|----------|------------|----------|-------|
| 80   | Argiloso | 90     | 50       | Colheita   | 3        | Alto  |
| 20   | Arenoso  | 30     | 300      | Transporte | 0        | Baixo |
| 50   | Misto    | 70     | 100      | Plantio    | 1        | Médio |

---

##  Modelo de Inteligência Artificial

###  Objetivo
Classificar o nível de risco operacional

###  Entradas
- Dados ambientais  
- Dados operacionais  
- Dados comportamentais  

###  Saída
- Classificação de risco:
  - Baixo  
  - Médio  
  - Alto  

###  Abordagem
- Modelos de classificação (Decision Tree, Random Forest)

### Justificativa da Abordagem

Os modelos de classificação foram escolhidos por sua eficiência na análise de múltiplas variáveis e capacidade de identificar padrões complexos.

- **Decision Tree**: permite fácil interpretação das decisões, sendo útil para explicar os fatores de risco.
- **Random Forest**: melhora a precisão ao combinar múltiplas árvores, reduzindo overfitting e aumentando a robustez do modelo.

Essa abordagem é ideal para cenários com dados heterogêneos e variáveis ambientais dinâmicas.

---

##  Uso da Inteligência Artificial

A Inteligência Artificial será utilizada para identificar padrões entre variáveis ambientais e operacionais, permitindo prever situações de risco antes que ocorram.

O modelo poderá evoluir com dados reais, tornando-se mais preciso ao longo do tempo.

---

##  Arquitetura da Solução

###  Diagrama (Mermaid)

```mermaid
flowchart LR
A[Sensores / APIs] --> B[Coleta de Dados]
B --> C[Processamento - Pandas]
C --> D[Modelo de IA]
D --> E[Motor de Decisão]
E --> F[API - FastAPI]
F --> G[Dashboard]
G --> H[Usuário]
 ```

## Tecnologias Utilizadas
- Python
- Pandas
- Scikit-learn
- FastAPI
- Streamlit

##  Interface
- Dashboard com mapa de risco
- Alertas em tempo real
- Recomendações automáticas

## Segurança

- Autenticação de usuários (JWT)  
- Controle de acesso por perfil (RBAC)  
- Proteção e criptografia de dados sensíveis  
- Registro de logs para auditoria  
- Garantia de integridade das informações  

##  Valor de Negócio
- Redução de custos com sinistros
- Aumento da eficiência operacional
- Produto escalável para seguradoras

##  Planejamento das Próximas Etapas

O desenvolvimento do **AgroGuardian AI** seguirá uma abordagem incremental, garantindo evolução contínua da solução:

###  Sprint 2 — Estruturação e Expansão dos Dados
- Definição final das variáveis do modelo  
- Criação e validação do dataset simulado  
- Análise exploratória inicial (correlações e padrões)  

###  Sprint 3 — Desenvolvimento do Modelo de IA
- Implementação de modelos de classificação (Decision Tree / Random Forest)  
- Treinamento e validação inicial do modelo  
- Avaliação de desempenho (acurácia e ajuste de parâmetros)  

###  Sprint 4 — Integração e Interface
- Desenvolvimento da API para comunicação com o modelo  
- Criação do dashboard interativo  
- Exibição de risco, alertas e recomendações em tempo real  

###  Sprint 5 — Testes e Validação
- Testes com diferentes cenários simulados  
- Ajustes no modelo e nas regras de decisão  
- Validação da consistência dos resultados  

###  Sprint 6 — Evolução e Escalabilidade
- Integração com dados reais (APIs e sensores)  
- Refinamento do modelo com novos dados
- Expansão das funcionalidades (automação e recomendações avançadas)

## 🎥 Apresentação em Vídeo

Link do vídeo: https://youtu.be/261MIbsOJ_M?si=QonzMxd4Xf-3H_bO
---

#  Sprint 2

Nesta etapa do Challenge Sompo Seguros, o projeto evoluiu da fase conceitual para uma implementação funcional, integrando Engenharia de Dados, Machine Learning e Visualização de Dados.

### Funcionalidades Implementadas

####  Geração de Dados

- Dataset agrícola simulado com mais de 1000 registros
- Variáveis ambientais, operacionais e históricas
- Classificação automática de risco

####  Banco de Dados

- Banco SQLite para persistência dos dados
- Armazenamento histórico das leituras
- Estrutura preparada para auditoria e rastreabilidade

####  Inteligência Artificial

- Modelo Random Forest
- Classificação dos riscos em:
  - Baixo
  - Médio
  - Alto
  - Crítico

####  Validação Estatística

- Accuracy Score
- Matriz de Confusão
- Classification Report
- Importância das Variáveis

####  Dashboard Interativo

- Visualização dos registros
- Distribuição dos níveis de risco
- Simulação de cenários
- Recomendações preventivas

---
#  Estrutura do Projeto

```text
AgroGuardianAI/
│
├── data/
│   └── dataset_sompo.csv
│
├── database/
│   └── agroguardian.db
│
├── dashboard/
│   └── app.py
│
├── src/
│   ├── dataset_generator.py
│   ├── database_setup.py
│   ├── model.py
│   └── menu.py
│
├── requirements.txt
│
└── README.md
```

---
#  Arquitetura da Solução

```mermaid
flowchart TD

A[Dataset Simulado] --> B[CSV]

B --> C[SQLite]

C --> D[Random Forest]

D --> E[Classificação de Risco]

E --> F[Dashboard Streamlit]

F --> G[Operador]

F --> H[Gestor]

F --> I[Seguradora]
```

---
#  Como Executar

Instalar dependências:

```bash
pip install -r requirements.txt
```

Executar menu principal:

```bash
python src/menu.py
```

Executar dashboard:

```bash
streamlit run dashboard/app.py
```

---

# 📸 Evidências da Implementação

## 1. Menu Principal

<img width="516" height="278" alt="image" src="https://github.com/user-attachments/assets/887ead74-07cc-4797-88b6-226a47413c90" />


O menu centraliza todas as funcionalidades do sistema.

---

## 2. Dataset Gerado

<img width="877" height="472" alt="image" src="https://github.com/user-attachments/assets/fa9c3e3c-529d-49f3-9e6f-f92e8566f095" />


Dataset simulado contendo variáveis ambientais, operacionais e históricas.

---

## 3. Banco de Dados SQLite

<img width="1171" height="646" alt="image" src="https://github.com/user-attachments/assets/82d09809-2258-4964-95fe-70197cda179d" />


Persistência dos dados para auditoria e rastreabilidade.

---

## 4. Distribuição dos Riscos
<img width="1783" height="570" alt="image" src="https://github.com/user-attachments/assets/4f567630-299f-4b78-afb5-1f57c6a5be74" />


Distribuição dos níveis de risco identificados pelo AgroGuardian AI a partir do dataset simulado. O gráfico permite visualizar a concentração de cenários classificados como Baixo, Médio, Alto e Crítico, auxiliando gestores e seguradoras na análise preventiva dos riscos operacionais.

---

## 5. Treinamento do Modelo

<img width="738" height="368" alt="image" src="https://github.com/user-attachments/assets/301cab04-fff0-44a7-8c2a-96ccf3a9e25f" />


Execução do treinamento do modelo Random Forest utilizando dados armazenados no banco SQLite. O processo inclui análise de correlação, separação dos dados em treino e teste e geração das previsões.

---

## 6. Accuracy do Modelo

<img width="124" height="79" alt="image" src="https://github.com/user-attachments/assets/ffa7d8eb-4b4a-4734-95a1-5f716e2bd9b6" />


O modelo Random Forest alcançou uma acurácia de **96%**, demonstrando alta capacidade de classificação dos níveis de risco operacionais com base nas variáveis ambientais e históricas analisadas.

---

## 7. Matriz de Confusão

<img width="525" height="412" alt="image" src="https://github.com/user-attachments/assets/9fc3520f-a792-4b53-a343-5bdf39b9f35c" />

A matriz de confusão evidencia que a maior parte das classificações ocorreu corretamente, demonstrando que o modelo é capaz de identificar padrões de risco operacional de forma confiável.

---

## 8. Importância das Variáveis

<img width="1771" height="399" alt="image" src="https://github.com/user-attachments/assets/d4ba09ba-a264-40be-a34b-3324f584e3aa" />


Identificação dos fatores que mais impactam o risco operacional.

---

## 9. Dashboard e Simulação de Cenários


<img width="1805" height="494" alt="image" src="https://github.com/user-attachments/assets/0ba61a68-837c-4098-9555-7350ba158585" />

Visualização dos indicadores e previsão de novos cenários.

---

## 10. Sistema de Recomendações
<img width="1793" height="456" alt="image" src="https://github.com/user-attachments/assets/02964c95-fe85-4724-9373-fdb933e7414b" />

Além da classificação de risco, o AgroGuardian AI gera recomendações preventivas automáticas para auxiliar operadores, gestores agrícolas e seguradoras na tomada de decisão.

As recomendações são geradas dinamicamente conforme o nível de risco identificado pelo modelo de Inteligência Artificial.

--- 
# 🎥 Apresentação em Vídeo

Link do vídeo:

https://youtu.be/jBynvIRIsOc

---
#  Sprint 3

Nesta terceira etapa do Challenge Sompo Seguros, o AgroGuardian AI evoluiu para um sistema integrado, conectando as fontes de dados, regras de análise de risco, banco de dados, modelo de Machine Learning e camada de visualização.

O objetivo desta Sprint foi transformar os componentes desenvolvidos anteriormente em um MVP funcional, demonstrando o fluxo completo de ponta a ponta:

> **Sensores e API externa → Backend Python → Análise de risco → Modelo de Machine Learning → Banco de Dados → Resultado para o usuário**

##  Objetivo

Integrar os componentes desenvolvidos nas etapas anteriores em um único fluxo funcional capaz de:

- Receber dados de telemetria;
- Obter dados ambientais por meio de API externa;
- Processar e validar os dados recebidos;
- Aplicar regras de risco;
- Executar o modelo preditivo;
- Gerar um score de risco;
- Persistir as informações no banco de dados;
- Registrar eventos e decisões por meio de logs.

---

#  Arquitetura da Solução

```text
ESP32 / Sensores
        │
        ▼
   Backend Python
        │
        ├──────────────► API Climática Externa
        │
        ▼
Validação e Análise de Risco
        │
        ▼
Modelo de Machine Learning
        │
        ▼
Persistência no Banco SQLite
        │
        ▼
Score de Risco e Alertas

```
#  Fontes de Dados

## Telemetria

Os dados operacionais são recebidos a partir de um **ESP32**, utilizando sensores simulados no **Wokwi**.

### Sensores utilizados

| Sensor | Variável monitorada |
|---|---|
| Potenciômetro | Umidade do solo |
| MPU6050 | Inclinação da máquina |
| Sensor de distância | Distância do corpo d'água |

### Umidade do solo

O potenciômetro é utilizado para simular a leitura da umidade do solo.

| Umidade | Condição | Risco |
|---|---|---|
| ≤ 50% | Seco/Adequado | LOW |
| > 50% até 70% | Úmido | MEDIUM |
| > 70% até 85% | Muito úmido | HIGH |
| > 85% | Próximo da saturação | CRITICAL |

---

## Inclinação da máquina

O sensor **MPU6050** é utilizado para identificar a inclinação da máquina.

As leituras são divididas em:

- **Pitch:** inclinação frontal/traseira;
- **Roll:** inclinação lateral.

| Inclinação absoluta | Risco |
|---|---|
| ≤ 5° | LOW |
| > 5° até 10° | MEDIUM |
| > 10° até 15° | HIGH |
| > 15° | CRITICAL |

---

## Distância do corpo d'água

A distância é utilizada como indicador de risco operacional relacionado à proximidade da máquina com áreas alagadas ou corpos d'água.

> **Observação:** devido às limitações de componentes disponíveis no Wokwi, o sensor utilizado na simulação representa o comportamento que seria obtido por um sensor LiDAR em um cenário real.

| Distância | Risco |
|---|---|
| > 100 m | LOW |
| 50–100 m | MEDIUM |
| 20–50 m | HIGH |
| < 20 m | CRITICAL |

---

#  Integração com API Climática

Para complementar os dados dos sensores, o sistema foi integrado a uma **API externa de dados climáticos**.

A integração é realizada pelo arquivo:

```text
weather_data_service.py
```

#  Machine Learning

O AgroGuardian AI utiliza um modelo de Machine Learning desenvolvido e treinado nas etapas anteriores do projeto para classificar o nível de risco operacional.

Na Sprint 3, o modelo foi integrado ao fluxo principal do sistema, recebendo os dados processados provenientes da telemetria e das fontes climáticas para realizar a previsão do risco.

As variáveis analisadas incluem informações relacionadas a:

- Umidade do solo;
- Inclinação da máquina;
- Distância do corpo d'água;
- Precipitação;
- Condições operacionais processadas pelo sistema.

Após o processamento dos dados, o modelo retorna:

- Classificação do risco previsto;
- Score preditivo;
- Probabilidade associada a cada nível de risco.

Os níveis de classificação utilizados pelo sistema são:

```text
LOW
MEDIUM
HIGH
CRITICAL
```

#  Persistência dos Dados

Os dados recebidos e processados pelo sistema são armazenados em um banco de dados **SQLite**.

Durante o fluxo de execução, as informações provenientes da telemetria e da integração com dados climáticos são processadas pelas regras de risco e pelo modelo de Machine Learning. Os resultados gerados são então persistidos no banco de dados, permitindo a manutenção de um histórico das análises realizadas.

A persistência dos dados permite:

- Armazenar as leituras recebidas pelo sistema;
- Manter um histórico das análises realizadas;
- Registrar os riscos identificados para cada variável;
- Armazenar o risco operacional identificado;
- Registrar as previsões realizadas pelo modelo de Machine Learning;
- Armazenar os scores preditivos gerados;
- Garantir maior rastreabilidade das informações processadas.

##  Dados Persistidos

Os registros armazenados no banco incluem:

```text
- Umidade do solo
- Pitch
- Roll
- Distância da água
- Precipitação

- Risco da umidade
- Risco do pitch
- Risco do roll
- Risco da distância
- Risco da precipitação

- Risco operacional
- Risco previsto pelo modelo
- Score preditivo

- Data e horário do registro
```
#  Segurança e Integridade

Nesta etapa, foram implementados cuidados básicos relacionados à proteção de informações sensíveis, à integridade da execução e à rastreabilidade das operações realizadas pelo sistema.

As medidas implementadas buscam evitar a exposição de dados sensíveis no repositório e permitir o acompanhamento de eventos importantes durante a execução da aplicação.

---

##  Variáveis de Ambiente

As informações utilizadas na integração com serviços externos são armazenadas em variáveis de ambiente por meio do arquivo:

```text
.env
```
##  Logs

O sistema possui um módulo responsável pelo registro de eventos importantes durante a execução da aplicação.

Os logs permitem acompanhar e rastrear as principais etapas do funcionamento do sistema, como:

- Inicialização do sistema;
- Recebimento dos dados;
- Processamento das informações;
- Execução das análises de risco;
- Execução do modelo de Machine Learning;
- Persistência dos resultados;
- Ocorrência de possíveis erros.

Os arquivos de log são armazenados na pasta:

```text
logs/
```

#  Fluxo de Processamento

O funcionamento integrado do AgroGuardian AI ocorre por meio de um fluxo contínuo que conecta a coleta de dados, o processamento das informações, a análise de risco, a previsão do modelo de Machine Learning e o armazenamento dos resultados.

O fluxo da solução ocorre da seguinte forma:

1. O sistema recebe os dados enviados pelo **ESP32**;
2. Os sensores fornecem as informações de telemetria relacionadas à umidade do solo, inclinação da máquina e distância do corpo d'água;
3. O backend recebe, organiza e processa os dados coletados;
4. Uma **API externa** fornece os dados de precipitação utilizados na análise;
5. As variáveis recebidas são avaliadas individualmente de acordo com as regras de classificação de risco;
6. Os dados processados são enviados ao modelo de **Machine Learning**;
7. O modelo realiza a previsão do risco operacional;
8. Com base no resultado da previsão, o sistema gera um **score preditivo**;
9. Os dados, riscos identificados, previsão e score são armazenados no banco de dados **SQLite**;
10. Os resultados ficam disponíveis para consulta e visualização pelo usuário.

De forma resumida, o fluxo pode ser representado da seguinte maneira:

```text
ESP32 / Sensores
        ↓
Recebimento dos dados de telemetria
        ↓
Backend em Python
        ↓
Integração com API Climática
        ↓
Processamento das variáveis
        ↓
Análise das regras de risco
        ↓
Modelo de Machine Learning
        ↓
Previsão do risco operacional
        ↓
Geração do score preditivo
        ↓
Persistência no SQLite
        ↓
Consulta e visualização dos resultados

```
#  Estrutura do Projeto

```text
agroguardian-ai/
│
├── .pio/
├── .vscode/
│
├── dashboard/
│
├── data/
│
├── database/
│
├── logs/
│
├── models/
│
├── src/
│   │
│   ├── __pycache__/
│   │
│   ├── ml/
│   │
│   ├── risk/
│   │
│   ├── sensors/
│   │
│   ├── weather/
│   │
│   ├── constants.h
│   ├── database_setup.py
│   ├── dataset_generator.py
│   ├── logger.py
│   ├── main.ino
│   ├── main.py
│   ├── menu.py
│   └── model.py
│
├── .env
├── .gitignore
├── diagram.json
├── platformio.ini
├── README.md
├── requirements.txt
└── wokwi.toml
```
#  Como Executar

## 1. Instalar as dependências

Com o Python instalado, execute o comando abaixo para instalar as bibliotecas necessárias:

```bash
pip install -r requirements.txt
```

---

## 2. Configurar as variáveis de ambiente

Crie um arquivo chamado:

```env
.env
```

No arquivo, configure as informações necessárias para os serviços externos utilizados pela aplicação.

> **Importante:** o arquivo `.env` não deve ser enviado ao repositório, pois contém informações específicas do ambiente de execução e possíveis dados sensíveis, como chaves de APIs.

---

## 3. Executar o sistema

Após instalar as dependências e configurar o ambiente, execute:

```bash
python src/menu.py
```

O menu principal será iniciado, permitindo a execução das funcionalidades disponíveis no sistema.

#  Funcionalidades Implementadas na Sprint 3

Nesta Sprint, o AgroGuardian AI evoluiu para a integração dos principais componentes desenvolvidos nas etapas anteriores, formando um fluxo funcional de ponta a ponta.

As principais funcionalidades implementadas foram:

- Integração com o ESP32 para recebimento de dados de telemetria;
- Recebimento e processamento das informações fornecidas pelos sensores;
- Integração com uma API externa para obtenção de dados climáticos;
- Obtenção da variável de precipitação para complementar a análise de risco;
- Análise das variáveis por meio de regras de classificação de risco;
- Integração com o modelo de Machine Learning desenvolvido anteriormente;
- Realização da previsão do risco operacional;
- Geração de score preditivo com base nas probabilidades retornadas pelo modelo;
- Classificação dos níveis de risco em `LOW`, `MEDIUM`, `HIGH` e `CRITICAL`;
- Persistência dos dados, análises e resultados no banco de dados SQLite;
- Armazenamento do histórico das leituras e análises realizadas;
- Implementação de logs para rastreamento de eventos e possíveis erros durante a execução;
- Utilização de variáveis de ambiente por meio do arquivo `.env`;
- Proteção de arquivos sensíveis e arquivos gerados durante a execução por meio do `.gitignore`.

Essas implementações representam a evolução do projeto para um **MVP integrado**, conectando fontes de dados, processamento, regras de risco, Machine Learning, persistência e mecanismos básicos de segurança e rastreabilidade.

#  Evolução do Projeto

O desenvolvimento do **AgroGuardian AI** foi realizado de forma incremental ao longo das Sprints.

##  Sprint 1

Concepção da solução, definição do problema, personas, variáveis de risco e arquitetura inicial.

##  Sprint 2

Desenvolvimento do dataset, estruturação do banco de dados, treinamento do modelo de Machine Learning, validações e desenvolvimento inicial da camada de visualização.

##  Sprint 3

Integração dos componentes desenvolvidos nas etapas anteriores em um fluxo funcional, conectando:

- Sensores e telemetria;
- Backend em Python;
- API externa;
- Regras de classificação de risco;
- Modelo de Machine Learning;
- Banco de dados;
- Registro de logs.

Nesta etapa, o foco principal foi transformar os componentes anteriormente desenvolvidos em uma solução integrada, permitindo demonstrar o fluxo de ponta a ponta.

---

#  Sprint 4

##  Objetivo

A Sprint 4 encerra o Challenge Sompo Seguros consolidando o protótipo integrado da Sprint 3 em um **MVP completo, estável e validado**. O foco não foi adicionar novas funcionalidades, e sim refinar o que já existia: organizar a arquitetura, tratar exceções e dados inconsistentes, validar a integração entre os componentes, reforçar a segurança e a rastreabilidade, e comprovar tudo isso com testes automatizados e um diagrama de arquitetura final.

##  Refinamento do Código e da Arquitetura

Três módulos novos foram adicionados a `src/` para organizar responsabilidades que antes estavam espalhadas ou implícitas no restante do código:

- **`src/exceptions.py`** - hierarquia de exceções da aplicação (`AgroGuardianError`, `DataValidationError`, `SensorReadingError`, `DatabaseError`, `ModelPredictionError`), utilizada para substituir tracebacks genéricos por mensagens específicas no menu e no dashboard;
- **`src/validation.py`** - validação de leituras individuais (limites físicos plausíveis de cada sensor, enum de risco `LOW/MEDIUM/HIGH/CRITICAL`) e limpeza de DataFrames em lote (duplicidades, valores ausentes e inconsistentes);
- **`src/config.py`** - leitura centralizada de variáveis de ambiente (arquivo `.env`), com valores padrão idênticos aos utilizados nas Sprints anteriores.

## Validação da Ordem de Execução do Menu

Como as opções do menu têm dependências entre si (ex.: "Treinar Modelo" depende de um dataset já gerado; "Exibir leitura dos sensores" depende do modelo treinado *e* do banco de dados preparado; "Abrir Dashboard" depende do dataset *e* do modelo), `src/exceptions.py` ganhou uma nova exceção, `WorkflowOrderError`, e `src/validation.py` ganhou três funções de checagem (`ensure_dataset_ready`, `ensure_model_ready`, `ensure_database_ready`).

Cada opção do menu chama a checagem correspondente **antes** de executar:

```python
elif option == "1":
    ensure_model_ready(MODEL_PATH)
    ensure_database_ready(DATABASE_PATH)
    show_sensor_readings()
```

Se o pré-requisito não foi cumprido, o usuário recebe uma mensagem que já indica qual opção do menu resolve o problema (ex.: *"Execute a opção '3 - Treinar Modelo' do menu antes de continuar"*), em vez de um traceback técnico. O laço principal do menu (`src/menu.py`) também passou a capturar cada exceção conhecida da aplicação separadamente (`WorkflowOrderError`, `SensorReadingError`, `DataValidationError`, `ModelPredictionError`, `DatabaseError`), com um `except Exception` final garantindo que nenhum erro não previsto derruba o sistema - o traceback completo vai para o log, e uma mensagem curta orienta o usuário a consultar a opção "6 - Visualizar logs".

##  Engenharia de Dados e Modelo

O tratamento de **missing values, duplicidades e dados inconsistentes** (item central desta Sprint) foi revisado em toda a extensão do pipeline:

- `sensors/serial_sensor_reader.parse_line` passou a rejeitar explicitamente valores `NaN`/infinitos - antes aceitos silenciosamente por `float("nan")` - que poderiam corromper as regras de risco;
- `weather_data_service.get_precipitation_mm` passou a validar que a precipitação retornada pela API é finita, não negativa e fisicamente plausível, com fallback seguro (`0.0 mm`) em caso de falha;
- `src/model.py` aplica `clean_dataframe()` antes do treinamento: remove linhas duplicadas, converte valores não numéricos em ausentes (tratados pelo `SimpleImputer` já existente no pipeline) e descarta registros com rótulo de risco inválido, imprimindo um relatório de limpeza;
- `ml/prediction_service.predict_dataframe` aplica a mesma limpeza a arquivos CSV enviados pelo dashboard, evitando que um arquivo externo malformado derrube a aplicação;
- `database/sensor_repository.prepare_sensor_record` valida e ajusta (quando necessário) cada snapshot antes de persisti-lo, impedindo que um valor fora do intervalo esperado ou um rótulo de risco desconhecido chegue ao banco de dados.

Em todos os casos, um valor numérico fora do intervalo plausível é ajustado (clipado) e registrado no log em vez de interromper o fluxo - já um dado estruturalmente inválido (não numérico, ausente ou um rótulo de risco desconhecido) é rejeitado com uma mensagem clara, exibida ao usuário.

##  Validação da Integração

O fluxo de ponta a ponta (sensores → clima → risco → Machine Learning → banco de dados) é exercitado de forma automatizada e determinística pelos testes de integração descritos abaixo, sem depender de hardware real ou da API climática externa - o que permite validar a integração de forma reproduzível em qualquer ambiente.

## Evolução do Dashboard

O dashboard (`dashboard/app.py`) deixou de ser apenas uma análise do dataset de treinamento em CSV e passou a ser um painel operacional conectado ao **banco de dados real** (`sensor_readings`), atendendo diretamente ao requisito de apresentar **score + histórico/tendência + alerta + recomendação**, com segmentação por equipamento, região e tipo de operação:

- **Conexão real com o banco:** `database/sensor_repository.fetch_sensor_history()` lê diretamente a tabela `sensor_readings`, que armazena todas as leituras salvas pela opção "1 - Exibir leitura dos sensores" do menu (dados vindos dos sensores) e, opcionalmente, leituras de demonstração inseridas por `scripts/seed_demo_data.py`. As métricas, os 4 gráficos, a tendência e os alertas refletem o conteúdo dessa tabela, e não uma simulação sobre o dataset de treino.
- **Contexto operacional:** cada leitura salva no banco é marcada com região, equipamento e tipo de operação, definidos no menu através da nova opção "7 - Selecionar contexto operacional" (`src/menu.py`). As colunas `region`, `equipment_id` e `operation_type` foram adicionadas à tabela `sensor_readings` via migração automática e retrocompatível (`database_setup._add_missing_sensor_reading_columns`), preservando os dados já existentes em bancos de Sprints anteriores;
- **Filtros de segmentação:** três seletores (região, tipo de operação, equipamento) no topo do painel filtram simultaneamente as métricas, os 4 gráficos, a tendência e os alertas exibidos abaixo;
- **Histórico e tendência de risco:** gráfico de linha do score preditivo médio por dia, segmentável por região, tipo de operação ou equipamento (dimensão escolhida pelo usuário em tempo real);
- **Alertas e recomendações:** a partir do recorte filtrado, o dashboard identifica o nível de risco predominante e exibe uma mensagem de alerta com critério explícito (LOW → nenhuma ação adicional; MEDIUM → reforçar observação; HIGH → reduzir velocidade e notificar o gestor; CRITICAL → interromper a operação imediatamente), junto com uma recomendação preventiva acionável;
- **Tratamento de exceções:** o carregamento do histórico e o simulador de cenário capturam `DatabaseError`/`DataValidationError`/`ModelPredictionError` especificamente, exibindo uma mensagem clara em vez de travar o dashboard - inclusive quando o banco ainda está vazio, caso em que o painel orienta o usuário a rodar as opções "4" e "1" do menu, mantendo o Simulador de Cenário disponível normalmente;
- **`scripts/seed_demo_data.py`**: script auxiliar usado **exclusivamente para popular o banco com leituras de demonstração** (testes e capturas de tela). Ele utiliza o mesmo pipeline de validação e o mesmo modelo treinado da aplicação, mas não depende do hardware simulado no Wokwi. O dashboard **não é dependente dele**: em uso normal, as leituras exibidas vêm dos sensores (ESP32/Wokwi) através da opção "1 - Exibir leitura dos sensores" do menu, e o painel lê tudo da mesma tabela `sensor_readings`, seja o registro proveniente do sensor ou do script de demonstração.

  Uso: `python scripts/seed_demo_data.py --n 70 --days 21 --reset`

  > ⚠️ **Atenção:** a flag `--reset` limpa a tabela `sensor_readings` antes de popular. Não utilize se quiser preservar leituras já coletadas pelo menu.

#### Evidências do Dashboard
> **Nota sobre os dados das evidências:** as capturas abaixo foram geradas com um histórico de demonstração populado por `scripts/seed_demo_data.py`, a fim de exibir uma variedade de regiões, equipamentos e níveis de risco. O dashboard, no entanto, também exibe as leituras coletadas pelos sensores: toda leitura feita pela opção "1" do menu é gravada na mesma tabela `sensor_readings` e aparece no painel junto com os demais registros.

**1. Painel operacional com filtros, métricas e gráficos (dados reais do banco)**

<img width="1919" height="868" alt="image" src="https://github.com/user-attachments/assets/184a31f6-8929-4053-9121-535b263b1060" />


**2. Histórico e tendência de risco segmentada por região/equipamento/operação**

<img width="1912" height="855" alt="image" src="https://github.com/user-attachments/assets/282c1795-1a12-4a24-9ae7-5607e0763728" />


**3. Alertas e recomendações para o recorte selecionado**

<img width="1894" height="788" alt="image" src="https://github.com/user-attachments/assets/eab628f5-e7a1-4679-a50f-7cc117caea1f" />
<img width="1890" height="757" alt="image" src="https://github.com/user-attachments/assets/dfc381af-f645-4b60-8923-a506846159ea" />




##  Segurança e Rastreabilidade

- **Variáveis de ambiente:** o arquivo `.env` (já protegido pelo `.gitignore`) passou a ser efetivamente utilizado através de `src/config.py` e da biblioteca `python-dotenv`, para o caminho do banco de dados, as coordenadas da API climática e os parâmetros da comunicação Serial. O arquivo `.env.example` documenta todas as variáveis suportadas;
- **Controle de acesso ao banco:** o arquivo SQLite (`database/agroguardian.db`) teve sua permissão restrita à leitura/escrita apenas pelo usuário do processo (`chmod 600`) e passou a ser criado com `PRAGMA foreign_keys = ON`;
- **Higiene do repositório:** o arquivo `database/agroguardian.db` - que contém dados operacionais gerados em tempo de execução - foi removido do versionamento (`git rm --cached`) e adicionado ao `.gitignore`, já que um banco de dados não deve ser versionado junto ao código-fonte;
- **Consultas parametrizadas:** todo o acesso ao banco de dados já utilizava (e continua utilizando) *placeholders* (`?`) nas consultas SQL, prevenindo injeção de SQL;
- **Rastreabilidade:** todas as camadas novas (`validation.py`, `config.py`, além dos módulos já existentes) registram no log (`logs/app.log`) os ajustes, descartes e erros ocorridos durante o processamento, sustentando a auditoria e a explicabilidade do score de risco.

### Detalhamento: evolução do logger

`src/logger.py` evoluiu de uma configuração mínima (`logging.basicConfig` escrevendo em um único arquivo, sem rotação e sem contexto) para uma camada de auditoria:

- **rotação por tamanho:** `logs/app.log` agora usa `RotatingFileHandler` (até 5 arquivos de ~1 MB cada), evitando crescimento ilimitado;
- **nível configurável:** respeita `AGROGUARDIAN_LOG_LEVEL` (`.env`), em vez de estar fixo em `INFO`;
- **formato com contexto:** cada linha inclui módulo, função e número da linha de origem, facilitando localizar a causa de um problema;
- **alertas no console:** eventos de severidade `WARNING` ou superior também aparecem no console do menu/dashboard, além de já estarem registrados em log;
- **`log_event()`:** padroniza o registro de entradas, saídas e decisões do sistema (leitura de sensor, previsão do modelo, persistência no banco, navegação no menu, opções rejeitadas por pré-requisito não cumprido) em um formato único e pesquisável;
- **log acessível ao usuário final:** a opção "6 - Visualizar logs" do menu e o expander "🧾 Rastreabilidade" do dashboard exibem as últimas linhas do arquivo diretamente para o operador, o gestor de frota ou o analista da seguradora - sem exigir acesso ao sistema de arquivos.

##  Testes Automatizados

Uma suíte de testes foi criada na pasta `tests/`, cobrindo tanto testes unitários quanto de integração:

```text
tests/
├── test_risk_service.py                    (unitário)
├── test_validation.py                       (unitário)
├── test_serial_sensor_reader.py             (unitário)
├── test_prediction_service.py               (unitário)
├── test_config.py                           (unitário)
├── test_database.py                         (integração - SQLite temporário)
├── test_dataset_cleaning_integration.py     (integração - limpeza de dataset)
├── test_workflow_validation.py              (unitário - ordem de execução do menu)
├── test_logger.py                           (unitário - log_event / rotação / leitura do log)
├── test_sensor_history.py                   (integração - histórico real e migração do banco)
└── test_end_to_end_pipeline.py              (integração - fluxo ponta a ponta)
```
### Testes de Erro e Resiliência

Além dos testes unitários e de integração, foram realizados testes específicos para validar o comportamento da aplicação diante de falhas e entradas inválidas. O objetivo foi garantir que erros não tratados não interrompam o sistema de forma inesperada e que o usuário receba mensagens claras sobre o problema ocorrido.

Foram validados os seguintes cenários:

- **Erro de conexão com o Wokwi/ESP32:** simulação de indisponibilidade da porta Serial durante a leitura dos sensores. A aplicação identifica a falha de conexão e apresenta uma mensagem de erro orientando a verificar se o simulador está em execução e se a porta configurada está correta.
- **Erro no Machine Learning:** execução do treinamento sem que o modelo esteja disponível ou sem a preparação necessária dos dados. O sistema impede a execução inválida e informa que o modelo precisa ser treinado antes da utilização.
- **Valores inconsistentes, duplicados e ausentes:** execução do pipeline com datasets contendo valores ausentes, registros duplicados e dados inconsistentes. A aplicação identifica e trata essas ocorrências antes do treinamento e da predição, evitando que dados inválidos comprometam o resultado.
- **Dados inválidos provenientes dos sensores:** valores não numéricos, `NaN`, infinitos ou estruturalmente inválidos são rejeitados durante a validação, enquanto valores numéricos fora dos limites físicos plausíveis são ajustados (clipped) e registrados no log.
- **Falhas no acesso a dados externos:** situações de erro ou dados inválidos provenientes da API climática são tratadas com fallback seguro, evitando a interrupção do pipeline.

As evidências desses testes demonstram o comportamento da aplicação em situações reais de falha, incluindo erros de conexão com o Wokwi, execução inadequada do Machine Learning e tratamento de datasets com inconsistências.

#### Evidências dos testes

**1. Erro de conexão com o Wokwi/ESP32**

O teste foi realizado com o simulador indisponível ou com a porta Serial incorreta. A aplicação captura a exceção de conexão e apresenta uma mensagem orientando a verificar a execução do Wokwi e a configuração da porta.

<img width="616" height="488" alt="image" src="https://github.com/user-attachments/assets/3208d425-886e-4f5d-a066-5f852e9b1b03" />

**2. Erro relacionado ao Machine Learning**

Foi realizada uma tentativa de execução do fluxo de Machine Learning sem que as condições necessárias para utilização do modelo estivessem disponíveis. O sistema identifica a situação e apresenta uma mensagem de erro em vez de permitir uma execução inválida.

<img width="949" height="454" alt="image" src="https://github.com/user-attachments/assets/42d6e1c3-36ea-4bbc-9309-f29f66436dc5" />

**3. Tratamento de valores inconsistentes, duplicidades e faltantes**

Foram utilizados dados contendo diferentes tipos de inconsistências para verificar o comportamento do processo de limpeza. O pipeline identifica registros duplicados, valores ausentes e valores inválidos antes de prosseguir para o treinamento ou predição.

<img width="1256" height="721" alt="image" src="https://github.com/user-attachments/assets/9546848f-a9cf-4149-92b5-1bc47274f5fe" />

<img width="1419" height="393" alt="image" src="https://github.com/user-attachments/assets/cbb2aca2-849e-464c-9783-a626a07aa1e1" />

<img width="1449" height="936" alt="image" src="https://github.com/user-attachments/assets/62460e5c-5e87-4aba-b384-45dd1588ac24" />


Esses testes complementam a suíte automatizada e comprovam a capacidade do sistema de **detectar, tratar e registrar falhas**, mantendo o fluxo da aplicação controlado e rastreável.

A descrição detalhada de cada um dos 50 testes (o que é verificado e por quê) está documentada em [`tests/README.md`](tests/README.md).

##  Diagrama de Arquitetura Final

O diagrama consolidado do fluxo de ponta a ponta (entrada → validação → banco → modelo → saída), já refletindo as mudanças desta Sprint, está documentado em [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

##  Estrutura do Projeto (atualizada)

```text
agroguardian-ai/
│
├── dashboard/
│   └── app.py
│
├── data/
├── database/
│   └── sensor_repository.py
│       (agora com fetch_sensor_history + colunas region/equipment_id/operation_type)
│
├── docs/
│   └── ARCHITECTURE.md          <- novo: diagrama de arquitetura final
│
├── logs/
├── models/
│
├── scripts/                     <- novo: script para popular o banco com dados de demonstração
│   └── seed_demo_data.py
│
├── src/
│   ├── ml/
│   ├── risk/
│   ├── sensors/
│   ├── weather/
│   │
│   ├── config.py                <- novo: configuração via .env
│   ├── exceptions.py            <- novo: exceções da aplicação
│   ├── validation.py            <- novo: validação e limpeza de dados
│   │
│   ├── database_setup.py
│   ├── dataset_generator.py
│   ├── logger.py
│   ├── main.py
│   ├── menu.py
│   └── model.py
│
├── tests/                       <- novo: testes unitários e de integração
│
├── .env.example                 <- novo: variáveis de ambiente suportadas
├── .gitignore
├── requirements.txt
├── requirements-dev.txt         <- novo: dependências de teste
└── README.md
```

##  Itens do Desafio Cobertos Nesta Sprint

- Refinamento do código e da arquitetura, com tratamento de exceções;
- Refinamento do acesso ao banco de dados e do pipeline de dados (missing values, duplicidades e inconsistências);
- Validação da integração entre os componentes do fluxo de ponta a ponta;
- Segurança e rastreabilidade consolidadas (variáveis de ambiente, controle de acesso ao banco, higiene do repositório);
- Testes automatizados (unitários e de integração);
- Dashboard evoluído para um painel operacional conectado ao banco de dados: score, histórico/tendência de risco e alertas/recomendações, com segmentação por região, tipo de operação e equipamento;
- Logger evoluído para uma camada de auditoria (rotação, contexto, `log_event`) e exposto ao usuário final pela opção "6" do menu e por um painel de rastreabilidade no dashboard;
- Validação da ordem de execução do menu (`WorkflowOrderError`), impedindo que o usuário execute uma opção antes de seu pré-requisito;
- Diagrama de arquitetura final.

---

#  🎥 Apresentação em Vídeo

https://youtu.be/SjJn_Q_CT3Q

---

#  Desenvolvimento

Projeto desenvolvido como parte do **Challenge Sompo Seguros — FIAP**, utilizando conceitos de:

- Python;
- Internet das Coisas;
- Banco de Dados;
- Engenharia de Dados;
- Machine Learning;
- Integração de Sistemas;
- APIs;
- Segurança da Informação.
