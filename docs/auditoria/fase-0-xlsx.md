# Auditoria do XLSX anual da SSP-SP (Fase 0 — issue #2)

- **Escopo:** estrutura, campos, filtro de São Carlos, volumes e riscos de layout dos microdados criminais georreferenciados da SSP-SP.
- **Data da extração:** 2026-12-16 (UTC).
- **Fonte:** `https://www.ssp.sp.gov.br/assets/estatistica/transparencia/spDados/SPDadosCriminais_{ANO}.xlsx`
- **Ferramentas:** Python 3.14, Polars 2.2.0, fastexcel 0.22.0 (leitura de XLSX via Calamine).
- **Privacidade:** este documento contém apenas metadados, nomes de colunas e contagens agregadas. Os arquivos brutos, scripts exploratórios, coordenadas e registros individuais permanecem fora do repositório.

## 1. Metadados e integridade dos arquivos

| Ano | Tamanho (bytes) | `Last-Modified` (GMT) | `ETag` | SHA-256 |
|---:|---:|---|---|---|
| 2022 | 199.282.273 | Tue, 30 Jun 2026 13:29:04 GMT | `"1dd089460b65e61"` | `608399e58e40da0d8dbb30d73db62add1408b4f354191c12f629b108b8f7e810` |
| 2023 | 218.413.769 | Tue, 30 Jun 2026 12:48:58 GMT | `"1dd088edc44a3c9"` | `84c595a451251b3c532f4483a672134813e5ec3e224ca27db58ec4854ee801df` |
| 2024 | 197.574.881 | Tue, 30 Jun 2026 12:51:30 GMT | `"1dd088f201fb5e1"` | `b58715efaf1128c971fc5113b5a856cbb29e3e09ece8706e2eec1827fbf10d26` |
| 2025 | 195.899.014 | Tue, 30 Jun 2026 12:53:42 GMT | `"1dd088f712a2186"` | `4ab5b40229d245a0f50b65e74ea9e9b7750bbdb3bff7b02d961d78b9c4143d8c` |
| 2026 | 156.001.199 | Thu, 26 Nov 2026 18:24:44 GMT | `"1dd7dd3618c1daf"` | `2277a07fa5cbb5051e6b4c1314b547ec31eef0dd1a5b4fb1d324c89e18f44f11` |

Todos os cinco arquivos estavam disponíveis com HTTP 200 e `Content-Type` de XLSX. O ano de 2026 tem atualização mais recente que os demais e ainda está incompleto (ver seção 4).

## 2. Estrutura dos workbooks

- **Abas de dados:** duas por ano, `JAN-JUN_{ANO}` e `JUL-DEZ_{ANO}`, com o cabeçalho na primeira linha (`header_row=0`).
- **Aba de metadados:** existe em todos os anos, sem cabeçalho tabular padrão.
  - 2022–2025: `CAMPOS_DA_TABELA_SPDADOS`
  - 2026: `Campos da Tabela_SPDADOS`
- **Importante:** em 2022–2025 a aba de metadados **não corresponde exatamente** aos nomes reais do cabeçalho das abas de dados (acentos, `CD_IBGE` vs. `COD IBGE` e, em 2022, colunas adicionais). A validação do pipeline deve usar o cabeçalho real, não apenas a aba de descrição.

## 3. Esquema real e mudanças entre anos

### 3.1 Campos presentes em todos os anos

Os 21 campos abaixo existem nos cinco anos (nas duas abas anuais), com os nomes atuais de 2026:

`NOME_DEPARTAMENTO`, `NOME_SECCIONAL`, `NOME_DELEGACIA`, `NUM_BO`, `ANO_BO`, `DATA_OCORRENCIA_BO`, `HORA_OCORRENCIA_BO`, `DESCR_SUBTIPOLOCAL`, `BAIRRO`, `LOGRADOURO`, `NUMERO_LOGRADOURO`, `LATITUDE`, `LONGITUDE`, `RUBRICA`, `DESCR_CONDUTA`, `NATUREZA_APURADA`, `MES_ESTATISTICA`, `ANO_ESTATISTICA`, `CMD`, `BTL`, `CIA`.

### 3.2 Campos com variação de nome ou presença

| Campo lógico | 2022 | 2023–2024 | 2025 | 2026 |
|---|---|---|---|---|
| Código IBGE do município | `CD_IBGE` | `CD_IBGE` | `CD_IBGE` | `COD IBGE` |
| Município de registro | `CIDADE` | `NOME_MUNICIPIO` | `NOME_MUNICIPIO` | `NOME_MUNICIPIO` |
| Data de registro/comunicação | `DATA_COMUNICACAO_BO` | `DATA_REGISTRO` | `DATA_REGISTRO` | `DATA_REGISTRO` |
| Período descrito | `DESCR_PERIODO` | `DESC_PERIODO` | `DESC_PERIODO` | `DESC_PERIODO` |
| Tipo de local (grupo) | ausente | ausente | `DESCR_TIPOLOCAL` | `DESCR_TIPOLOCAL` |
| Município da circunscrição | `NOME_MUNICIPIO_CIRCUNCRIÇÃO` | idem | idem | `NOME_MUNICIPIO_CIRCUNSCRICAO` |
| Delegacia da circunscrição | `NOME_DELEGACIA_CIRCUNCRIÇÃO` | idem | idem | `NOME_DELEGACIA_CIRCUNSCRICAO` |
| Departamento da circunscrição | `NOME_DEPARTAMENTO_CIRCUNCRIÇÃO` | idem | idem | `NOME_DEPARTAMENTO_CIRCUNSCRICAO` |
| Seccional da circunscrição | `NOME_SECCIONAL_CIRCUNCRIÇÃO` | idem | idem | `NOME_SECCIONAL_CIRCUNSCRICAO` |

Resumo das mudanças de layout:

- **2022 → 2023:** `CIDADE` → `NOME_MUNICIPIO`; `DATA_COMUNICACAO_BO` → `DATA_REGISTRO`; `DESCR_PERIODO` → `DESC_PERIODO`.
- **2024 → 2025:** inclusão de `DESCR_TIPOLOCAL`.
- **2025 → 2026:** `CD_IBGE` → `COD IBGE`; remoção dos acentos em `CIRCUNCRIÇÃO` nas quatro colunas de circunscrição (`CIRCUNCRIÇÃO` → `CIRCUNSCRICAO`); mudança do nome da aba de metadados.
- **2022:** cabeçalho com `DESCR_PERIODO` (com R), `CIDADE`, `DATA_COMUNICACAO_BO` e `CD_IBGE`.
- **Contagem de colunas:** 2022–2024 têm 29 colunas; 2025–2026 têm 30.

### 3.3 Tipos inferidos e riscos de conversão

- `LATITUDE` e `LONGITUDE` foram lidas como `Float64` em todos os anos, **exceto `JAN-JUN_2026`**, em que foram lidas como `String` (com valores não numéricos não vazios; 18.456 linhas em cada coluna). Em `JUL-DEZ_2026` voltaram a ser `Float64`.
- `NUMERO_LOGRADOURO` foi lido como `String` em `JAN-JUN_2022` e como `Float64` nos demais períodos.
- `DATA_REGISTRO`, `DATA_OCORRENCIA_BO`, `HORA_OCORRENCIA_BO` foram lidas como `Datetime` sem timezone explícita; `HORA_OCORRENCIA_BO` representa apenas o horário e tem muitos nulos.
- A inferência de tipos pode mudar conforme a quantidade de linhas amostradas (`n_rows`); o pipeline deve aplicar um schema explícito e converter os campos de forma controlada, sem depender do tipo inferido.

### 3.4 Campos obrigatórios e opcionais/condicionais

Critério adotado: campo **obrigatório** é uma coluna lógica necessária para o pipeline após normalização de nomes; `obrigatório no dado` abaixo indica as colunas que não tiveram nenhum nulo observado em nenhum ano. Campos com nulos observados são **opcionais/condicionais** e precisam de regra de tratamento nas issues seguintes (#3, #4 e #5).

| Campo lógico | Papel | Nulos observados (2022–2026) | Tratamento inicial |
|---|---|---|---|
| Código IBGE (`CD_IBGE`/`COD IBGE`) | obrigatório | 0 | Chave de filtro de São Carlos (`3548906`). |
| Data de ocorrência (`DATA_OCORRENCIA_BO`) | obrigatório | 27.797 | Nulos e inválidos a definir na #3. |
| Natureza (`NATUREZA_APURADA`) | obrigatório | 0 | Base para o dicionário da #5. |
| Ano e mês estatísticos (`ANO_ESTATISTICA`, `MES_ESTATISTICA`) | obrigatórios | 0 | Validar contra o ano do arquivo e meses esperados. |
| Município de circunscrição (`NOME_MUNICIPIO_CIRCUNCRIÇÃO`/`...CIRCUNSCRICAO`) | obrigatório para validação | 0 | Conferir com o código IBGE. |
| `NOME_DEPARTAMENTO`, `NOME_SECCIONAL`, `NOME_DELEGACIA` | estruturais | 0 | Obrigatórios no dado. |
| `NUM_BO`, `ANO_BO` | identificação interna | 0 | **Não publicar** (identificador de boletim). |
| `LOGRADOURO`, `NUMERO_LOGRADOURO`, `BAIRRO` | localização | 0 / 1.014.357 / 38.195 | `LOGRADOURO` e `NUMERO_LOGRADOURO` **não publicar**; `BAIRRO` depende da #5/#7. |
| `LATITUDE`, `LONGITUDE` | georreferência | 469.615 / 469.614 (+ valores textuais em 2026) | **Não publicar coordenadas exatas**; agregar em célula H3 na #4. |
| `DESCR_SUBTIPOLOCAL` | local | 0 | Candidato a dicionário na #5. |
| `DESCR_TIPOLOCAL` | local | 0 onde existe | Ausente em 2022–2024; fallback `Não classificado`. |
| `DATA_REGISTRO`/`DATA_COMUNICACAO_BO` | registro | 1 (2023) / 3.181 (2022) | Não é a data do filtro principal; validar na #3. |
| `HORA_OCORRENCIA_BO` | horário | 1.748.516 | Opcional; não usar isoladamente. |
| `DESC_PERIODO`/`DESCR_PERIODO` | período | 359.469 (2022) | Opcional/condicional; normalizar nome. |
| `RUBRICA`, `DESCR_CONDUTA` | classificação | 0 / 0 (1 em `RUBRICA` em 2025) | **Não publicar** em recortes sensíveis; mapear na #5/#6. |
| `CMD`, `BTL`, `CIA` | área PM | 0 | Estrutural; pode ser usado em validação. |

## 4. Filtro de São Carlos e volume

### 4.1 Regra de filtro

O código IBGE `3548906` identifica São Carlos. A coluna de código muda de nome ao longo dos anos:

- 2022–2025: `CD_IBGE`
- 2026: `COD IBGE`

Em todas as abas anuais, `codigo_ibge == 3548906` coincidiu exatamente com `NOME_MUNICIPIO_CIRCUNCRIÇÃO` (2022–2025) ou `NOME_MUNICIPIO_CIRCUNSCRICAO` (2026) igual a `S.CARLOS`. Portanto:

- **Filtro primário:** `codigo_ibge == 3548906` (coluna `CD_IBGE` ou `COD IBGE`, conforme o ano).
- **Validação de sanidade:** `municipio_circunscricao == "S.CARLOS"` após `trim` e caixa alta.
- **Não usar sozinho:**
  - `NOME_MUNICIPIO` (2023–2026): é o município de registro e pode divergir do município da ocorrência em poucas linhas.
  - `CIDADE` (2022): apresenta variações com espaços à direita (`S.CARLOS` com trailing spaces) e divergência em relação ao código IBGE; normalizar com `trim` se for usada como conferência.

### 4.2 Volume total e de São Carlos

| Ano | Linhas `JAN-JUN` | Linhas `JUL-DEZ` | Total de linhas | Linhas de São Carlos (`JAN-JUN` / `JUL-DEZ`) | Total São Carlos |
|---:|---:|---:|---:|---:|---:|
| 2022 | 583.999 | 613.974 | 1.197.973 | 2.849 / 3.155 | 6.004 |
| 2023 | 618.397 | 623.514 | 1.241.911 | 2.631 / 3.018 | 5.649 |
| 2024 | 592.391 | 599.423 | 1.191.814 | 2.441 / 2.890 | 5.331 |
| 2025 | 585.427 | 575.705 | 1.161.132 | 2.395 / 2.589 | 4.984 |
| 2026* | 555.404 | 355.457 | 910.861 | 2.402 / 1.539 | 3.941 |

\* 2026 está parcial: `JAN-JUN_2026` cobre os meses 1–6 e `JUL-DEZ_2026` cobre apenas os meses 7–10 (dados disponíveis até outubro de 2026 na extração). Os meses 11 e 12 não estão preenchidos.

### 4.3 São Carlos por mês (todas as naturezas)

| Mês | 2022 | 2023 | 2024 | 2025 | 2026* |
|---:|---:|---:|---:|---:|---:|
| Janeiro | 422 | 486 | 418 | 473 | 373 |
| Fevereiro | 366 | 406 | 372 | 446 | 309 |
| Março | 555 | 469 | 426 | 393 | 455 |
| Abril | 482 | 354 | 390 | 371 | 461 |
| Maio | 475 | 438 | 425 | 355 | 421 |
| Junho | 549 | 478 | 410 | 357 | 383 |
| Julho | 436 | 383 | 451 | 382 | 372 |
| Agosto | 490 | 424 | 394 | 414 | 396 |
| Setembro | 459 | 452 | 437 | 428 | 328 |
| Outubro | 461 | 452 | 450 | 412 | 443 |
| Novembro | 818 | 850 | 720 | 621 | — |
| Dezembro | 491 | 457 | 438 | 332 | — |

Observação: os totais de novembro em 2022–2025 estão acima da média dos demais meses; o motivo (revisão, duplicidade ou característica real dos dados) deve ser investigado na issue #3 antes de publicar tendências.

## 5. Riscos e regras de validação propostas para o pipeline

### 5.1 Validações de esquema (bloqueantes)

1. **Abas esperadas:** exigir uma aba de metadados (`campos` no nome, case-insensitive) e duas abas de dados no padrão `JAN-JUN_{ANO}` e `JUL-DEZ_{ANO}`. Falhar se a estrutura mudar.
2. **Cabeçalho na linha 0:** ler dados com `header_row=0`; falhar se a primeira linha não contiver os campos obrigatórios.
3. **Mapa de aliases explícito:** normalizar nomes de coluna com remoção de acentos e mapeamento por ano:
   - `CD_IBGE` / `COD IBGE` → `codigo_ibge`
   - `CIDADE` (2022) / `NOME_MUNICIPIO` → `municipio_registro`
   - `DATA_COMUNICACAO_BO` (2022) / `DATA_REGISTRO` → `data_registro`
   - `DESCR_PERIODO` (2022) / `DESC_PERIODO` → `periodo_descrito`
   - `NOME_MUNICIPIO_CIRCUNCRIÇÃO` / `NOME_MUNICIPIO_CIRCUNSCRICAO` → `municipio_circunscricao`
   - `NOME_DELEGACIA_CIRCUNCRIÇÃO` / `...CIRCUNSCRICAO` → `delegacia_circunscricao`
   - `NOME_DEPARTAMENTO_CIRCUNCRIÇÃO` / `...CIRCUNSCRICAO` → `departamento_circunscricao`
   - `NOME_SECCIONAL_CIRCUNCRIÇÃO` / `...CIRCUNSCRICAO` → `seccional_circunscricao`
   - `DESCR_TIPOLOCAL` → `tipo_local` (ausente em 2022–2024; fallback `Não classificado`)
4. **Colunas obrigatórias:** exigir `codigo_ibge`, `data_ocorrencia_bo`, `natureza_apurada`, `ano_estatistica`, `mes_estatistica` e `municipio_circunscricao`; qualquer ausência deve interromper o ETL.
5. **Conversão explícita de tipos:** datas como data/hora; códigos e coordenadas como numérico, inclusive quando vierem como texto (ex.: `LATITUDE`/`LONGITUDE` em `JAN-JUN_2026`). Não confiar no dtype inferido pelo leitor.
6. **Comparação de integridade:** registrar `ETag`, `Last-Modified`, tamanho e SHA-256 por arquivo; disparar revisão quando o hash mudar sem que o pipeline tenha sido atualizado.

### 5.2 Validações de conteúdo e anomalias (alertar/revisar)

1. **Filtro de São Carlos:** conferir que todo registro com `codigo_ibge == 3548906` tem `municipio_circunscricao` normalizado igual a `S.CARLOS`, e vice-versa.
2. **Ano e meses:** `ano_estatistica` deve ser igual ao ano do arquivo; `mes_estatistica` deve estar entre 1–6 em `JAN-JUN` e 7–12 em `JUL-DEZ` (exceto ano corrente incompleto, que pode ter menos meses).
3. **Variação de volume:** alertar se o total de linhas ou de São Carlos variar além de uma faixa esperada em relação à extração anterior/ano anterior. Em 2026, considerar explicitamente a cobertura parcial (meses 1–10).
4. **Nulos relevantes:** monitorar taxa de nulos de `DATA_OCORRENCIA_BO`, `LATITUDE`, `LONGITUDE`, `BAIRRO` e `NUMERO_LOGRADOURO`; mudanças bruscas indicam alteração de layout ou de preenchimento.
5. **Valores fora do domínio:** municípios desconhecidos, `mes_estatistica` fora de 1–12, datas fora do ano do arquivo, coordenadas não numéricas ou fora de faixa (tratamento detalhado nas issues #3 e #4).
6. **Normalização de texto:** aplicar `trim` e normalização de caixa em campos categóricos (ex.: `CIDADE` em 2022 tem valores com espaços à direita); manter dicionário de variantes na #5/#7.
7. **Novos campos/abas:** qualquer coluna ou aba não prevista no mapa de aliases deve gerar aviso e exigir revisão antes de publicar.

### 5.3 Limites deste documento

- Não define ainda o tratamento final de datas inválidas (#3), coordenadas e células H3 (#4), agrupamento de naturezas e categorias sensíveis (#5) nem regras de publicação/supressão (#6).
- Nenhum registro individual, endereço, coordenada exata, número de boletim ou dado sensível foi copiado para este repositório.
