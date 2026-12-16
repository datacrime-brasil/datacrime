# Auditoria da qualidade das datas (Fase 0 — issue #3)

- **Escopo:** datas de ocorrência, registro/comunicação, mês/ano estatísticos e horário dos microdados da SSP-SP para São Carlos.
- **Data da extração:** 2026-12-16 (UTC).
- **Base:** XLSX anuais de 2022–2026 auditados na issue #2 (`docs/auditoria/fase-0-xlsx.md`).
- **Filtro de São Carlos:** `CD_IBGE` (2022–2025) ou `COD IBGE` (2026) igual a `3548906`, validado contra `municipio_circunscricao == "S.CARLOS"`.
- **Privacidade:** apenas contagens e distribuições agregadas; nenhum registro individual, número de BO ou coordenada foi exportado para o repositório.

## 1. Campos de data e premissas

| Campo lógico | Coluna por ano | Uso |
|---|---|---|
| Data do fato | `DATA_OCORRENCIA_BO` (todos os anos) | Data de referência para filtros e agregações do site. |
| Data de registro/comunicação | `DATA_COMUNICACAO_BO` (2022); `DATA_REGISTRO` (2023–2026) | Cálculo da defasagem de registro; **não** é o filtro principal do site. |
| Mês/ano estatísticos | `MES_ESTATISTICA`, `ANO_ESTATISTICA` | Conferência de competência e cobertura; `ANO_ESTATISTICA` coincide com o ano do arquivo em todos os registros de São Carlos. |
| Horário | `HORA_OCORRENCIA_BO` | Campo separado, opcional e com muitos nulos; não usado para definir o dia. |

Premissas verificadas:

- Todas as colunas de data foram lidas como `Datetime` sem timezone explícita.
- Em todos os registros com `DATA_OCORRENCIA_BO` preenchida, o horário é `00:00:00` (data sem componente de hora); portanto não há ambiguidade de virada de dia por fuso.
- Convenção do site: interpretar e armazenar a data do fato no calendário de `America/Sao_Paulo`, como data ISO (`YYYY-MM-DD`), com filtro inclusivo `[início, fim]`.

## 2. Validade e anomalias das datas (São Carlos)

| Ano | Linhas SC | Nulos `DATA_OCORRENCIA_BO` | Nulos data de registro | Nulos `HORA_OCORRENCIA_BO` | Datas futuras (> 2026-12-16) | Ocorrência fora do ano do arquivo | Ocorrência antes de 2022 | Menor data de ocorrência | Maior data de ocorrência |
|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 2022 | 6.004 | 123 (2,05%) | 35 (0,58%) | 2.301 (38,32%) | 0 | 90 (1,50%) | 90 | 2004-08-20 | 2022-12-31 |
| 2023 | 5.649 | 4 (0,07%) | 0 | 1.890 (33,46%) | 0 | 127 (2,25%) | 16 | 2004-11-05 | 2023-12-30 |
| 2024 | 5.331 | 0 | 0 | 1.747 (32,77%) | 0 | 114 (2,14%) | 15 | 2005-05-11 | 2024-12-31 |
| 2025 | 4.984 | 0 | 0 | 1.445 (28,99%) | 0 | 94 (1,89%) | 3 | 2012-12-27 | 2025-12-31 |
| 2026* | 3.941 | 0 | 0 | 1.404 (35,63%) | 0 | 94 (2,39%) | 5 | 2006-01-01 | 2026-10-31 |

\* 2026 parcial: dados disponíveis até 31/10/2026 na extração.

Resumo:

- Não foram encontrados valores de data não parseáveis nas colunas de data; os problemas observados são nulos e datas fora do ano de competência.
- **Datas futuras:** nenhuma em nenhum ano.
- **Nulos de ocorrência:** relevantes apenas em 2022 (123 linhas) e 2023 (4 linhas); zerados em 2024–2026.
- **Nulos de registro:** apenas em 2022 (35 linhas).
- **Registros com ocorrência fora do ano do arquivo:** 519 linhas no total (2,00% das 25.909 linhas de São Carlos), sendo 129 anteriores a 2022 (0,50%) e 390 dentro da janela 2022–2026 que precisariam ser realocadas para o ano correto da ocorrência.
- **`HORA_OCORRENCIA_BO`:** nula em 29%–38% das linhas por ano; quando preenchida, aparece como horário do Excel com data-base `1899-12-31` (e um valor atípico com data em 2000 em `JUL-DEZ_2023`). Deve ser tratada apenas como horário opcional, nunca como data do fato.

## 3. Defasagem entre ocorrência e registro

Pares válidos com `DATA_OCORRENCIA_BO` e data de registro preenchidas, em dias corridos (`data_registro - data_ocorrencia`):

| Ano | Pares válidos | Mediana | p90 | p95 | p99 | Máximo | Negativos (registro antes da ocorrência) | > 365 dias | > 730 dias |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2022 | 5.846 | 1 | 9 | 21 | 140 | 6.577 | 0 | 19 | 6 |
| 2023 | 5.645 | 1 | 9 | 26 | 173 | 6.940 | 0 | 25 | 13 |
| 2024 | 5.331 | 1 | 9 | 25 | 181 | 6.912 | 2 | 31 | 21 |
| 2025 | 4.984 | 1 | 10 | 23 | 130 | 4.748 | 1 | 18 | 4 |
| 2026* | 3.941 | 1 | 13 | 33 | 186 | 7.586 | 0 | 20 | 13 |

\* 2026 parcial até 31/10.

Leitura:

- A maioria dos registros é registrada em até 7 dias (mediana de 1 dia); o p90 fica entre 9 e 13 dias e o p95 entre 21 e 33 dias.
- Há uma cauda longa de casos registrados mais de um ano depois da ocorrência (até 7.586 dias no extremo), que exige regra de cobertura por ano da ocorrência (ver seção 6).
- Registro anterior à ocorrência é raro: 3 linhas no total (2024 e 2025), com mínimo de -4 dias; tratar como anomalia de qualidade.

### 3.1 Diferença entre mês/ano estatísticos e mês/ano da ocorrência

`MES_ESTATISTICA`/`ANO_ESTATISTICA` representam a competência em que o registro entrou na estatística oficial (mês do registro), não a data do fato. Distribuição da diferença em meses (`competência estatística - mês da ocorrência`):

| Ano | Pares válidos | Mesmo mês | 1–2 meses | 3–6 meses | 7–12 meses | 13–24 meses | 25+ meses | Máximo (meses) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2022 | 5.881 | 5.253 | 530 | 58 | 26 | 9 | 5 | 216 |
| 2023 | 5.645 | 5.077 | 458 | 58 | 32 | 7 | 13 | 228 |
| 2024 | 5.331 | 4.748 | 469 | 64 | 20 | 10 | 20 | 227 |
| 2025 | 4.984 | 4.431 | 468 | 54 | 23 | 4 | 4 | 156 |
| 2026* | 3.941 | 3.471 | 374 | 60 | 16 | 7 | 13 | 249 |

A maior parte (cerca de 89%–90%) tem competência estatística igual ao mês da ocorrência; a diferença cresce nos mesmos casos de cauda longa de defasagem. A competência estatística não deve ser usada como data do fato.

## 4. Cobertura disponível

| Ano | Meses com dados de ocorrência | Abas | Observação |
|---:|---|---|---|
| 2022 | 1–12 | `JAN-JUN_2022`, `JUL-DEZ_2022` | Cobertura anual completa. |
| 2023 | 1–12 | `JAN-JUN_2023`, `JUL-DEZ_2023` | Cobertura anual completa. |
| 2024 | 1–12 | `JAN-JUN_2024`, `JUL-DEZ_2024` | Cobertura anual completa. |
| 2025 | 1–12 | `JAN-JUN_2025`, `JUL-DEZ_2025` | Cobertura anual completa. |
| 2026 | 1–10 | `JAN-JUN_2026`, `JUL-DEZ_2026` | **Parcial:** a aba `JUL-DEZ_2026` contém apenas julho–outubro. |

- Última data de ocorrência coberta na extração: **2026-10-31**.
- Em 2026, a diferença de 46 dias entre a última data coberta e a extração (2026-12-16) é superior ao p95 de defasagem de registro observado (21–33 dias), indicando competências ainda pendentes de publicação.
- Períodos fora da cobertura não devem ser preenchidos com zero; a UI deve indicar indisponibilidade.

## 5. Investigação do pico de novembro

O pico de volume em novembro de 2022–2025 apontado na issue #2 persiste tanto pela competência estatística quanto pela data de ocorrência:

| Ano | Novembro por `MES_ESTATISTICA` | Novembro por data de ocorrência (dentro do ano) | Média mensal dos outros meses (`MES_ESTATISTICA`) |
|---:|---:|---:|---:|
| 2022 | 818 | 790 | 471,5 |
| 2023 | 850 | 843 | 436,3 |
| 2024 | 720 | 730 | 419,2 |
| 2025 | 621 | 614 | 396,6 |

- Chaves `NUM_BO` + `ANO_BO` repetidas existem em todos os anos (ex.: 553 linhas excedentes sobre chaves únicas em 2022) e podem refletir múltiplos registros por boletim; ainda assim, não explicam o pico: as linhas de novembro atribuídas a chaves repetidas são poucas em relação ao excesso de volume.
- A causa do pico não foi determinada nesta auditoria. Recomenda-se conferir os totais mensais de São Carlos com as estatísticas mensais oficiais da SSP (“Números sem Mistério”) na Fase 1 antes de publicar tendências; até lá, tratar novembro como anomalia documentada.

## 6. Regras de tratamento e descarte

### 6.1 Filtro de datas do site

1. A data de referência é sempre `DATA_OCORRENCIA_BO` (data do fato), convertida para data ISO no calendário `America/Sao_Paulo`.
2. O filtro de período é inclusivo nas duas pontas: `inicio <= data <= fim`.
3. A data de registro/comunicação e `MES_ESTATISTICA`/`ANO_ESTATISTICA` não entram no filtro público.

### 6.2 Datas ausentes ou inválidas

- **Não imputar** data ausente ou inválida com base na data de registro, competência estatística ou média.
- Excluir esses registros de qualquer agrupamento por data e registrar a contagem agregada na metadata de qualidade do ETL (por ano e por tipo de anomalia).
- Se surgirem datas futuras em relação à extração ou datas não parseáveis em cargas futuras, excluir do público e disparar alerta de validação.

### 6.3 Ocorrências fora do ano do arquivo

- Datas de ocorrência válidas fora do ano do arquivo representam principalmente registros tardios e **não são inválidas**.
- **Regra proposta para a Fase 1:** particionar os JSONs públicos pelo **ano da ocorrência** (`DATA_OCORRENCIA_BO`), e não pelo ano do arquivo de origem. Assim, um registro de 2022 presente no arquivo de 2023 entra em `2022.json` (ou no ano correspondente dentro da cobertura).
- **Cobertura pública adotada:** 2022-01-01 até a última data disponível (2026-10-31 nesta extração). Registros com ocorrência anterior a 2022 (129 linhas; 0,50%) ficam fora dos JSONs públicos e são contabilizados apenas na metadata de qualidade/cobertura.
- Essa regra precisa ser confirmada com o desenvolvedor antes da implementação da Fase 1, pois implica que arquivos anuais possam receber registros de anos anteriores e que a cobertura seja explicitamente documentada na metodologia.

### 6.4 Anomalias de registro

- Registros com data de registro anterior à ocorrência (3 linhas no total, -4 a -1 dias) devem ser marcados como anomalia de qualidade; a data do fato permanece a de ocorrência, salvo revisão manual futura.
- Defasagens acima de 365 dias (113 linhas) e 730 dias (57 linhas) devem ser contabilizadas em métricas de qualidade; não descartar automaticamente sem decisão da Fase 1.

## 7. Defasagem esperada e critérios de aviso de dados preliminares

Com base na extração de 2026-12-16:

- **Defasagem de registro esperada:** mediana de 1 dia; p90 de 9–13 dias; p95 de 21–33 dias. A cauda longa passa de 1 ano em 113 linhas.
- **Critérios propostos para marcar um ano como preliminar na UI:**
  1. ser o ano mais recente/ano da extração e não ter cobertura até 31/12; ou
  2. ter o último mês coberto incompleto ou competências recentes ausentes; ou
  3. a distância entre a data de extração e a última data de ocorrência coberta exceder **33 dias** (p95 observado).
- **Critério de revisão:** mudança de `ETag`, `Last-Modified` ou SHA-256 do XLSX em relação à extração anterior deve gerar aviso de que os dados daquele ano podem ter sido revisados.
- **Aplicação atual:** 2026 deve ser exibido como **preliminar**, com cobertura até outubro e aviso de que novembro/dezembro ainda não estão disponíveis; 2022–2025 têm cobertura anual completa na extração, sujeitos a revisão caso o arquivo mude.

## 8. Critérios de aceite da issue #3

- [x] Relatório com métricas de qualidade por ano.
- [x] Regras de descarte/tratamento de datas inválidas definidas.
- [x] Defasagem esperada e critérios de aviso de dados preliminares registrados.
