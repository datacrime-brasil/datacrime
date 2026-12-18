# Auditoria de cobertura e qualidade das coordenadas (Fase 0 — issue #4)

- **Escopo:** coordenadas geográficas dos microdados da SSP-SP para São Carlos, cobertura por ano, duplicidades, pontos fora do município e definição da agregação H3 publicável.
- **Data da extração:** 2026-12-16 (UTC).
- **Base:** XLSX anuais de 2022–2026 auditados na issue #2 (`docs/auditoria/fase-0-xlsx.md`).
- **Filtro de São Carlos:** `CD_IBGE` (2022–2025) ou `COD IBGE` (2026) igual a `3548906`.
- **Polígono municipal:** malha oficial do IBGE (`/api/v3/malhas/municipios/3548906`, qualidade máxima), usada apenas para validar se o ponto está dentro do município.
- **Privacidade:** este documento contém apenas contagens e percentuais agregados. Nenhuma coordenada exata, célula H3 nominal, célula/bairro com menos de 5 registros, endereço ou registro individual foi exportado para o repositório.

## 1. Regra de validação de coordenada

Uma coordenada foi considerada **válida para o mapa** quando:

1. latitude e longitude são numéricas e finitas;
2. latitude está em `[-90, 90]` e longitude em `[-180, 180]`;
3. o par não é `(0, 0)`;
4. o ponto está dentro do polígono oficial de São Carlos.

Fora dessa regra, o registro entra apenas nas métricas de cobertura e **não** é plotado nem agregado em célula pública.

## 2. Cobertura por ano

| Ano | Linhas SC | Nulos de coordenada | Não numéricos | Pares `(0,0)` | Válidos em faixa* | Fora do polígono | Válidos dentro do município | Cobertura final |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2022 | 6.004 | 457 (7,61%) | 0 | 1.553 (25,87%) | 3.864 (64,36%) | 8 (0,13%) | 3.856 | **64,22%** |
| 2023 | 5.649 | 476 (8,43%) | 0 | 1.359 (24,06%) | 3.814 (67,52%) | 0 | 3.814 | **67,52%** |
| 2024 | 5.331 | 493 (9,25%) | 0 | 1.341 (25,15%) | 3.497 (65,60%) | 1 (0,02%) | 3.496 | **65,58%** |
| 2025 | 4.984 | 358 (7,18%) | 0 | 1.399 (28,07%) | 3.227 (64,75%) | 7 (0,14%) | 3.220 | **64,61%** |
| 2026* | 3.941 | 0 | 52 (1,32%) | 1.133 (28,75%) | 2.756 (69,93%) | 7 (0,18%) | 2.749 | **69,75%** |

\* 2026 parcial: dados disponíveis até 31/10/2026.
\* *Válidos em faixa* = numéricos, dentro dos limites globais e diferentes de `(0,0)`; a cobertura final é a parcela dentro do polígono de São Carlos sobre todas as linhas de São Carlos.

Leitura:

- A cobertura final de coordenadas utilizáveis fica entre **64,2% e 69,8%** dos registros de São Carlos por ano.
- **Cerca de 24%–29% dos registros vêm com `(0,0)`**, que deve ser tratado como ausência de georreferência, não como ponto no oceano.
- Nulos variam de 0% a 9,25%; em 2026 há 52 valores não numéricos em `JAN-JUN_2026`, além de campos originalmente lidos como texto (ver #2).
- Pontos válidos fora do polígono são residuais (0 a 8 por ano; no máximo 0,25% dos válidos em faixa), compatíveis com generalização de limite/precisão de geocodificação; serão descartados do mapa.

## 3. Duplicidade e precisão efetiva

Pares exatos de coordenadas entre os registros válidos dentro do município:

| Ano | Registros válidos | Pares únicos | Pares repetidos | Registros em pares repetidos | % de registros em pares repetidos | Máximo de registros em um mesmo par |
|---:|---:|---:|---:|---:|---:|---:|
| 2022 | 3.856 | 2.399 | 469 | 1.926 | 49,95% | 112 |
| 2023 | 3.814 | 2.409 | 478 | 1.883 | 49,37% | 127 |
| 2024 | 3.496 | 2.431 | 396 | 1.461 | 41,79% | 128 |
| 2025 | 3.220 | 2.239 | 368 | 1.349 | 41,89% | 65 |
| 2026* | 2.749 | 1.826 | 397 | 1.320 | 48,02% | 26 |

\* 2026 parcial até 31/10.

Leitura:

- Entre **42% e 50%** dos registros válidos compartilham a coordenada exata com pelo menos outro registro. Isso é compatível com geocodificação por logradouro/centroide e com a repetição de ocorrências no mesmo local; **não** deve ser interpretado como precisão submétrica.
- Um mesmo par de coordenadas pode concentrar até 128 registros no período, o que reforça a necessidade de agregar em H3 e nunca publicar pontos exatos.
- A precisão efetiva para o mapa público será a da célula H3 de resolução 9, não a da coordenada original.

## 4. Agregação H3 resolução 9

Métricas médias das células H3:

| Resolução | Área média (km²) | Aresta média (m) | Avaliação |
|---:|---:|---:|---|
| 7 | 5,1613 | 1.406,5 | Muito grossa para mapa urbano. |
| 8 | 0,7373 | 531,4 | Coarse; perde detalhe intraurbano. |
| **9** | **0,1053** | **200,8** | **Equilíbrio entre detalhe urbano e privacidade; resolução mínima adotada.** |
| 10 | 0,0150 | 75,9 | Granular demais para publicação e risco de reidentificação. |
| 11 | 0,0021 | 28,7 | Inadequada para dados públicos. |

Distribuição dos registros válidos por célula H3 resolução 9:

| Ano | Células com registros | Registros válidos | Mediana por célula | p90 | Máximo | Células com < 5 registros | Registros em células < 5 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 2022 | 479 | 3.856 | 4 | 19 | 179 | 253 | 526 |
| 2023 | 474 | 3.814 | 5 | 17 | 202 | 221 | 437 |
| 2024 | 495 | 3.496 | 4 | 15 | 201 | 250 | 504 |
| 2025 | 506 | 3.220 | 4 | 14 | 106 | 285 | 552 |
| 2026* | 489 | 2.749 | 3 | 13 | 49 | 287 | 571 |
| **Todos os anos (união)** | **693** | **17.135** | **10** | **61** | **574** | **241** | **448** |

\* 2026 parcial até 31/10.

Leitura:

- A resolução 9 produz células de ~0,105 km² (aresta ~201 m), adequadas para um mapa de calor urbano sem expor coordenadas exatas.
- Entre **221 e 287 células por ano** teriam menos de 5 registros e precisariam ser suprimidas na publicação, conforme a matriz de privacidade. Isso reduz a cobertura visível do mapa e deve ser informado na metodologia.
- A resolução 9 fica confirmada como **agregação mínima publicável**; a resolução 10 não deve ser usada em dados públicos.

## 5. Regras de tratamento e descarte

1. **Coordenadas válidas:** seguir a regra da seção 1. Somente esses registros entram no cálculo das células H3 públicas.
2. **`(0,0)`:** tratar como coordenada ausente; excluir do mapa e contabilizar em `qualidade`/cobertura. Não substituir por centroide municipal ou de bairro.
3. **Nulos e não numéricos:** excluir do mapa; não imputar. Contabilizar por ano e por tipo de anomalia.
4. **Fora do polígono:** excluir do mapa de São Carlos; não fazer snapping para o limite. Registrar a contagem agregada.
5. **Sem publicação de coordenadas:** os JSONs públicos devem conter apenas `h3_res9` (ID da célula) e contagens agregadas; nunca latitude/longitude, endereço, logradouro ou número.
6. **Supressão:** células com menos de 5 registros não são publicadas; categorias sensíveis não são publicadas por célula (regra detalhada na #6).
7. **Cobertura:** a metodologia deve informar a cobertura final por ano (64,2%–69,8%) e explicar que registros sem coordenada válida não aparecem no mapa, mas permanecem nos totais municipais.

## 6. Limitações e decisões para as próximas fases

- O recorte de cobertura por **categoria criminal** depende do dicionário da #5 e das regras de sensibilidade da #6; não foi aberto nesta issue para evitar classificação precipitada e exposição de categorias sensíveis.
- A precisão original é limitada por geocodificação repetida; a agregação H3 resolução 9 é a salvaguarda para o mapa público.
- A contagem de células com menos de 5 registros mostra que a supressão vai reduzir bastante o detalhe em áreas de baixa incidência; a UI deve comunicar isso sem preencher lacunas com zero.
- Polígono de bairros e normalização de nomes continuam na #7.

## 7. Critérios de aceite da issue #4

- [x] Métricas de cobertura documentadas.
- [x] Regra de tratamento e descarte definida.
- [x] Cobertura geográfica prevista para exibição na metodologia.
- [x] H3 resolução 9 confirmada como agregação mínima publicável.
