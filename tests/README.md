# Testes Automatizados — AgroGuardian AI

Esta pasta contém a suíte de testes automatizados criada na Sprint 4 (itens 3, 4 e 6 do desafio), usando o módulo `unittest` da biblioteca padrão do Python (sem dependências externas obrigatórias).

## Como rodar

Da raiz do projeto:

```bash
python -m unittest discover -s tests -v
```

Ou, se preferir instalar as dependências opcionais listadas em `requirements-dev.txt` (inclui `pytest`):

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Os testes de integração (`test_database.py`, `test_dataset_cleaning_integration.py`, `test_end_to_end_pipeline.py`) usam bancos SQLite temporários e um modelo de Machine Learning "fake" (`DummyClassifier` do scikit-learn) criados e descartados durante a própria execução — em nenhum momento eles leem ou escrevem no banco real (`database/agroguardian.db`) nem no modelo treinado real (`models/operational_risk_model.joblib`).

No total são **50 testes**: 42 testes unitários e 8 testes de integração, distribuídos em 8 arquivos. Cada teste tem, no próprio código, um comentário (`#`) explicando o que ele verifica e por quê — o resumo abaixo é a versão consolidada dessas explicações.

---

## Testes Unitários

### `test_risk_service.py` (7 testes)

Testa `src/risk_service.py`, responsável por transformar leituras de sensores e dados climáticos em níveis de risco (LOW/MEDIUM/HIGH/CRITICAL).

- **`EvaluatePrecipitationRiskTests.test_precipitation_thresholds`** — Verifica se `evaluate_precipitation_risk` mapeia corretamente a precipitação (mm) para cada faixa de risco, testando os dois extremos de cada faixa (o maior valor ainda aceito e o menor valor que já pertence à próxima faixa), para garantir que os limites (`<=`, `>`) estão implementados corretamente.
- **`GetHighestRiskTests.test_returns_the_most_severe_level_in_each_scenario`** — Verifica se `get_highest_risk` sempre retorna o nível de maior severidade recebido, cobrindo três formatos de entrada: vários níveis diferentes, um único valor, e vários valores iguais (empate).
- **`EvaluateOperationalRiskTests.test_all_low_stays_low`** — Caso base: quando nenhum fator indica risco, o resultado final também deve ser LOW. Serve de referência para as demais regras, que partem deste cenário e alteram apenas o(s) fator(es) sob teste.
- **`EvaluateOperationalRiskTests.test_any_critical_input_is_critical`** — Verifica a regra de maior prioridade: se o ESP32 ou a precipitação já indicam CRITICAL, o risco final é CRITICAL imediatamente, sem depender de nenhuma outra combinação.
- **`EvaluateOperationalRiskTests.test_high_precipitation_combined_with_another_high_factor_is_critical`** — Verifica a regra combinatória central: precipitação HIGH junto de qualquer outro fator também HIGH (solo, inclinação longitudinal, inclinação lateral ou proximidade da água) deve escalar o resultado para CRITICAL. Os quatro fatores usam a mesma regra no código-fonte, por isso são testados em um único laço em vez de quatro métodos separados.
- **`EvaluateOperationalRiskTests.test_medium_factor_count_threshold`** — Verifica a regra de contagem: dois ou mais fatores em MEDIUM ao mesmo tempo escalam o resultado para HIGH, mas um único fator MEDIUM isolado não é suficiente. Os dois lados dessa fronteira (1 fator vs. 2 fatores) são testados juntos por serem o mesmo teste de limite.
- **`EvaluateOperationalRiskTests.test_fallback_picks_the_highest_between_sensor_and_precipitation_risk`** — Quando nenhuma regra combinatória é acionada, o resultado cai no fallback `get_highest_risk(sensor_operational_risk, precipitation_risk)`. Testa os dois lados dessa comparação vencendo, para garantir que o fallback não favorece sempre o mesmo lado.

### `test_validation.py` (14 testes)

Testa `src/validation.py`, o módulo central do item 3 (tratamento de missing values, duplicidades e dados inconsistentes).

- **`ClampNumericFieldTests.test_clamping_behavior_at_and_around_the_valid_range`** — Um valor dentro do intervalo plausível deve ser devolvido sem alteração; um valor abaixo ou acima do intervalo deve ser ajustado (clipado) para o limite mais próximo, em vez de gerar erro — é assim que o sistema absorve ruído de sensor sem quebrar o fluxo.
- **`ClampNumericFieldTests.test_numeric_string_is_converted_before_validation`** — Valores recebidos como texto numérico (comum em leituras Serial e em CSVs) devem ser convertidos para float normalmente antes de aplicar as regras de intervalo.
- **`ClampNumericFieldTests.test_structurally_invalid_values_raise_data_validation_error`** — Valores que não representam uma leitura válida de forma alguma (texto não numérico, ausência de valor `None`, ou os casos especiais NaN/infinito, que `float()` aceita silenciosamente) devem ser rejeitados com uma exceção clara, em vez de contaminar o restante do processamento com um número sem sentido.
- **`ClampNumericFieldTests.test_field_without_declared_range_is_passed_through`** — Campos que não possuem um intervalo físico definido em `NUMERIC_FIELD_RANGES` (ex.: `predictive_risk_score`) devem ser apenas convertidos para float, sem nenhum ajuste de limite.
- **`ValidateRiskLabelTests.test_valid_label_is_normalized_to_uppercase`** — Um rótulo de risco válido, mesmo em minúsculas, deve ser aceito e normalizado para maiúsculas, garantindo consistência antes da persistência ou exibição.
- **`ValidateRiskLabelTests.test_unknown_or_wrong_type_values_raise`** — Um valor que não pertence ao enum LOW/MEDIUM/HIGH/CRITICAL — seja uma string desconhecida ou um tipo totalmente diferente (ex.: um número) — não pode ser "corrigido" automaticamente como um valor numérico fora de faixa: deve ser rejeitado.
- **`ValidateSensorReadingTests.test_returns_a_sanitized_copy_without_mutating_the_input`** — Verifica duas garantias ao mesmo tempo: o dicionário original passado pelo chamador não pode ser alterado, e a cópia retornada deve vir com os valores ajustados aos limites plausíveis e os rótulos de risco normalizados em maiúsculas.
- **`ValidateSensorReadingTests.test_invalid_risk_field_raises`** — Se qualquer campo de risco do snapshot contiver um valor fora do enum esperado, a validação deve falhar, impedindo que um dado corrompido chegue a ser persistido no banco.
- **`CleanDataframeTests.test_missing_required_column_raises`** — Um arquivo sem as colunas exigidas pelo modelo é um problema estrutural que não pode ser "limpo" — deve ser rejeitado imediatamente, antes de qualquer outra etapa de limpeza.
- **`CleanDataframeTests.test_duplicates_are_removed`** — Linhas totalmente duplicadas (ex.: um mesmo registro enviado ou lido duas vezes) devem ser removidas, e a quantidade removida deve aparecer no relatório de limpeza.
- **`CleanDataframeTests.test_non_numeric_values_are_coerced_to_missing`** — Um valor não numérico em uma coluna que deveria ser numérica (ex.: erro de digitação ou de sensor em um CSV) não deve derrubar o processamento: ele é convertido em ausente (NaN), que o `SimpleImputer` do pipeline de ML já sabe tratar.
- **`CleanDataframeTests.test_out_of_range_values_are_clipped`** — Valores numéricos válidos, mas fora do intervalo fisicamente plausível, devem ser ajustados aos limites (mesma lógica de `clamp_numeric_field`, aqui aplicada a uma coluna inteira) e a quantidade de ajustes deve constar no relatório.
- **`CleanDataframeTests.test_rows_are_dropped_only_when_all_numeric_values_are_missing`** — Testa os dois lados da mesma decisão: uma linha sem nenhum valor numérico válido não tem informação alguma para processar e deve ser descartada; já uma linha com apenas alguns valores ausentes deve ser mantida, pois o `SimpleImputer` do pipeline consegue preencher o que falta a partir das demais linhas.
- **`CleanDataframeTests.test_report_can_be_formatted_as_text`** — Verifica se `format_cleaning_report` transforma o relatório (um dicionário) em um texto legível, pronto para ser exibido no menu ou no dashboard — testado separadamente por ser uma função de apresentação, e não de limpeza de dados.

### `test_serial_sensor_reader.py` (5 testes)

Testa `src/sensors/serial_sensor_reader.py`, responsável por interpretar as linhas enviadas pelo ESP32 via Serial.

- **`ParseLineTests.test_valid_line_is_parsed_completely`** — Caminho feliz: uma linha completa e bem formada deve ser convertida em um dicionário com os valores numéricos como float e os campos de risco como string, servindo de referência para os demais testes.
- **`ParseLineTests.test_missing_required_field_returns_none`** — Se qualquer campo obrigatório (sensor ou risco) não vier na mensagem, a leitura inteira deve ser descartada (`None`) — o sistema aguarda o próximo ciclo em vez de trabalhar com um snapshot incompleto.
- **`ParseLineTests.test_invalid_numeric_values_are_rejected`** — Qualquer valor que não represente um número de sensor confiável deve descartar a leitura inteira: texto não numérico (erro de leitura) e os casos especiais `"nan"` e `"inf"`/`"-inf"` (que Python aceita como float válido, mas que na prática indicam uma leitura corrompida do sensor). Os quatro casos exercitam o mesmo comportamento de descarte, por isso ficam agrupados em um único teste.
- **`ParseLineTests.test_empty_line_returns_none`** — Um ciclo de leitura sem nenhum conteúdo (linha vazia) é diferente de uma linha malformada: também deve resultar em `None`, sem tentar interpretar nada.
- **`ParseLineTests.test_extraneous_or_malformed_tokens_are_ignored`** — Um campo desconhecido (fora de `SENSOR_FIELDS`/`RISK_FIELDS`) ou um trecho sem o separador `"="` não devem impedir a leitura dos demais campos válidos — ambos os casos testam a mesma tolerância do parser a "ruído" na mensagem, então ficam no mesmo teste.

### `test_prediction_service.py` (12 testes)

Testa `src/ml/prediction_service.py`, responsável por preparar os dados e obter a previsão do modelo de Machine Learning.

- **`LoadModelTests.test_missing_model_file_raises_model_prediction_error`** — Se o arquivo do modelo treinado não existir (ex.: o treinamento ainda não foi executado), `load_model` deve levantar um erro claro orientando o usuário a treinar o modelo, em vez de um `FileNotFoundError` genérico.
- **`PreparePredictionDataTests.test_returns_dataframe_with_expected_columns`** — Caminho feliz: uma leitura completa deve virar um DataFrame de uma única linha, com exatamente as colunas na ordem esperada pelo modelo (`MODEL_FEATURES`).
- **`PreparePredictionDataTests.test_missing_feature_raises_data_validation_error`** — Se faltar qualquer uma das variáveis exigidas pelo modelo, a previsão não deve nem ser tentada — o erro é levantado antes de chamar o modelo.
- **`PreparePredictionDataTests.test_out_of_range_value_is_clamped_instead_of_raising`** — Um valor fisicamente implausível (ex.: 250% de umidade do solo) não deve impedir a previsão: o valor é ajustado ao limite plausível antes de alimentar o modelo, mantendo o sistema operacional mesmo diante de ruído do sensor.
- **`PreparePredictionDataTests.test_nan_value_raises_data_validation_error`** — Ao contrário do valor fora de faixa (que é ajustável), um valor NaN indica uma leitura estruturalmente corrompida e deve ser rejeitado com erro, não silenciosamente ignorado.
- **`RiskScoreTests.test_calculate_predictive_risk_score`** — Testa a média ponderada pelas probabilidades de cada classe (caso típico) e o limite superior da escala (100, quando a probabilidade de CRITICAL é 100%) — as duas pontas do mesmo cálculo, agrupadas no mesmo teste. Usa `assertAlmostEqual` porque o arredondamento de ponto flutuante (`round(16.665, 2)`) pode produzir `16.66` em vez de `16.67`, dependendo da representação binária do número.
- **`RiskScoreTests.test_calculate_predictive_risk_scores_batch`** — A versão em lote deve aplicar exatamente a mesma lógica do cálculo individual a cada linha de probabilidades — testada separadamente por operar sobre uma matriz (usada pelo dashboard), e não sobre um único dicionário.
- **`GetPredictionTests.test_result_contains_expected_keys`** — Verifica se `get_prediction` combina classe prevista, score e probabilidades em um único resultado, garantindo que as três chaves usadas pelo restante da aplicação (menu e dashboard) sempre estão presentes.
- **`ValidatePredictionDataframeTests.test_validates_column_presence`** — Testa os dois lados da mesma verificação: um DataFrame sem as colunas exigidas deve ser rejeitado, e um DataFrame completo deve passar sem levantar exceção.
- **`PredictDataframeTests.test_enriched_dataframe_has_new_columns`** — O DataFrame resultante deve conter, além das colunas originais, as previsões (`predicted_risk`, `predictive_risk_score`) e a coluna auxiliar `absolute_inclination` usada pelo dashboard.
- **`PredictDataframeTests.test_duplicate_rows_are_removed_before_prediction`** — Um arquivo em lote com linhas duplicadas (situação comum em exportações de dados) deve ser limpo antes da previsão. Usa `return_report=True` para conferir que a duplicidade foi contabilizada e efetivamente removida.
- **`PredictDataframeTests.test_all_rows_invalid_raises_data_validation_error`** — Se, depois da limpeza, não sobrar nenhuma linha aproveitável (ex.: um arquivo totalmente vazio ou corrompido), a função deve avisar claramente em vez de tentar prever sobre um DataFrame vazio.

### `test_config.py` (4 testes)

Testa `src/config.py`, responsável por ler as variáveis de ambiente do `.env` (item 6 — segurança e configuração).

- **`GetStrTests.test_unset_and_set_and_empty_environment_variable`** — Verifica se `get_str` devolve o valor padrão quando a variável não existe, devolve o valor da variável quando ela está definida, e trata uma variável definida como string vazia da mesma forma que uma variável ausente (cai no padrão) — um `.env` com uma linha em branco não deve virar um valor vazio inesperado em produção.
- **`GetFloatTests.test_unset_valid_and_invalid_environment_variable`** — Verifica se `get_float` devolve o valor padrão quando a variável não existe, converte corretamente uma variável numérica válida, e cai no valor padrão quando a variável existe mas não pode ser convertida para float, em vez de propagar um `ValueError` e derrubar a inicialização da aplicação.
- **`GetIntTests.test_unset_valid_and_invalid_environment_variable`** — Mesmo comportamento de `GetFloatTests`, mas para `get_int` (usada, por exemplo, para `AGROGUARDIAN_SERIAL_BAUD_RATE`).
- **`ConfigValueTypesTests.test_exposed_config_values_have_the_expected_types`** — Verifica apenas o *tipo* dos valores expostos pelo módulo (`DATABASE_PATH`, coordenadas climáticas e parâmetros da Serial), sem assumir um conteúdo fixo: caso a máquina de quem executa os testes já possua um `.env` customizado (esperado e incentivado — ver `.env.example`), os valores reais podem ser diferentes dos padrões de fábrica, e isso não deve ser tratado como falha de teste.

---

## Testes de Integração

### `test_database.py` (5 testes)

Testa o fluxo completo de `database/sensor_repository.py` + `src/database_setup.py` contra um banco SQLite temporário (nunca o banco real).

- **`test_create_tables_creates_the_database_file`** — `create_tables` (chamada pela opção "4 - Preparar Banco de Dados" do menu) deve criar o arquivo `.db` no caminho configurado, mesmo que ele ainda não exista.
- **`test_save_sensor_record_persists_a_valid_reading`** — Caminho feliz: uma leitura válida e completa deve resultar em exatamente uma linha nova na tabela `sensor_readings`.
- **`test_invalid_or_incomplete_readings_are_rejected_before_writing`** — Duas formas diferentes de dado inválido — um campo obrigatório ausente e um rótulo de risco fora do enum esperado — devem ser rejeitadas com `DataValidationError`, e nenhuma delas pode chegar a gravar uma linha no banco: a validação acontece antes de qualquer acesso à conexão SQLite.
- **`test_out_of_range_numeric_value_is_clamped_and_still_persisted`** — Ao contrário de um rótulo de risco inválido, um valor numérico fora do intervalo plausível (aqui, uma umidade do solo de 500%) não impede a gravação: o valor é ajustado ao limite antes de ser salvo, e é esse valor ajustado que deve aparecer no banco.
- **`test_persisted_record_contains_exactly_the_expected_fields`** — `prepare_sensor_record` deve selecionar exatamente os campos listados em `PERSISTED_FIELDS` — nem a mais (ex.: o dicionário `risk_probabilities`, que só existe em memória) nem a menos — garantindo que o esquema da tabela e o dado gravado permaneçam alinhados.

### `test_dataset_cleaning_integration.py` (1 teste)

Testa `clean_dataframe` aplicada a um CSV real (o mesmo caminho percorrido por `src/model.py` ao treinar o modelo).

- **`test_full_cleaning_pipeline_matches_model_py_behaviour`** — Único teste do arquivo, de propósito: roda a limpeza real sobre um dataset que combina, ao mesmo tempo, uma duplicata, um valor fora de faixa, um valor não numérico e um rótulo de risco inválido — exatamente a combinação de problemas que `src/model.py` precisa suportar em um dataset real. Dividir isso em vários testes menores obrigaria a recriar o mesmo CSV várias vezes sem ganhar clareza adicional. O teste confirma: a contagem final de linhas (5 de entrada − 1 duplicata − 1 rótulo inválido = 3), que nenhum valor de feature ultrapassa os limites plausíveis após a limpeza, e que todos os rótulos restantes pertencem ao conjunto de riscos válido.

### `test_end_to_end_pipeline.py` (2 testes)

Simula o fluxo ponta a ponta (ESP32 → clima → risco → ML → banco), usando um banco SQLite temporário e um modelo de ML "fake" (`DummyClassifier`).

- **`test_pipeline_runs_end_to_end_and_persists_the_result`** — Roda o fluxo completo (leitura → clima → risco → ML → gravação) uma única vez, com um cenário tranquilo (tudo LOW), e confirma que o resultado é coerente e que exatamente uma linha foi gravada no banco temporário — a prova de que os componentes se encaixam de ponta a ponta.
- **`test_pipeline_is_deterministic_for_the_same_input`** — Roda o mesmo cenário (agora um caso crítico) duas vezes seguidas e compara os dois resultados: o fluxo não pode depender de estado escondido ou de acaso — a mesma entrada sempre deve produzir o mesmo risco operacional e a mesma previsão. Também confirma, com um cenário diferente do teste anterior, que sensores em condição crítica realmente resultam em risco operacional CRITICAL.

---

## Observações

- Todos os comentários explicativos ficam no código como comentários `#` (não como docstrings), justamente para não aparecerem na saída do `unittest -v`/`pytest -v` no console.
- Sempre que dois ou mais casos testam exatamente a mesma regra de negócio (ex.: os dois extremos de uma faixa, ou os dois lados de uma comparação), eles foram agrupados em um único método de teste usando `subTest()` — isso mantém a granularidade de falha por caso (o relatório aponta exatamente qual subcaso falhou) sem inflar artificialmente a contagem de testes.
