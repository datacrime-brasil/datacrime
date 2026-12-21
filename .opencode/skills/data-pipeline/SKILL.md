---
name: data-pipeline
description: Use ao implementar ou alterar o downloader, ETL, geração de JSONs anuais, indice.json, estado.json ou heartbeat.json do pipeline de dados da SSP-SP.
---

# Data Pipeline

Convenções para construir e modificar o pipeline estático da SSP-SP para São Carlos. As regras do `AGENTS.md` continuam obrigatórias; o pipeline gera dados locais e o push Git deve ser feito pelo desenvolvedor fora da ai-jail.

## Arquitetura

```text
SSP-SP (XLSX anual)
      │ HEAD / ETag / Last-Modified
      ▼
GitHub Actions (cron semanal + workflow_dispatch)
      ├─ baixa somente os anos que mudaram
      ├─ extrai São Carlos, normaliza e agrega
      ├─ grava public/data/AAAA.json + estado.json
      ├─ mantém apenas metadados/hashes (XLSX bruto não é redistribuído)
      ├─ roda testes e build estático
      └─ publica no GitHub Pages

Usuário ◄── site estático + JSONs anuais (soma por período no navegador)
```

Sem backend, banco de dados, API própria, Cloudflare, AWS ou Git LFS.

## Stack do pipeline

- Python + `uv` + Polars com `calamine` + H3 + Shapely.
- Testes com `pytest`; lint com Ruff quando configurado.
- Dados consultáveis: arquivos JSON estáticos por ano, sem particionar por dia.

## Estrutura de saída (planejada)

- `public/data/indice.json`: anos disponíveis, cobertura, versão, data de extração e dicionários.
- `public/data/AAAA.json`: séries anuais compactas (ex.: `2022.json` … `2026.json`).
- `data/estado.json`: metadados de download (`ETag`, `Last-Modified`, SHA-256, URL, data da extração).
- `public/geo/hexagonos.geojson` e `public/geo/bairros.geojson`: geometrias usadas, quando aplicável.
- `heartbeat.json`: execução bem-sucedida do workflow.

O contrato exato dos campos deve ser confirmado com as decisões da Fase 0/1 antes de ser tratado como definitivo.

## Contrato de dados

Formato compacto planejado, com dias como índices inteiros:

- `totaisMunicipio`: `[diaDoAno, categoriaId, total]` para todas as categorias.
- `celulas`: `[diaDoAno, celulaId, categoriaId, tipoLocalId, total]` somente para categorias não sensíveis.
- `bairros`: `[diaDoAno, bairroId, categoriaId, total]` somente para categorias não sensíveis.
- `recortesAmplos`: totais pré-agregados de categorias sensíveis, já com supressão.

Dicionários de células, categorias, tipos de local e bairros ficam em `indice.json` ou arquivo estático separado, conforme decisão do projeto.

## Regras de transformação

- Filtrar apenas o município de São Carlos.
- Usar data do fato, datas inicial e final inclusivas e fuso `America/Sao_Paulo`.
- **Nunca preencher datas sem dados com zero.**
- Normalizar naturezas em famílias legíveis; o que não for reconhecido fica como `Não classificado`, sem imputação.
- Normalizar bairros por dicionário de variantes (ex.: `Vila`/`Vl`).
- Atribuir H3 resolução 9 às coordenadas válidas; coordenadas inválidas/ausentes ficam fora do mapa e a cobertura deve ser reportada.
- Gerar JSON determinístico e compacto; a compressão gzip é responsabilidade do GitHub Pages, sem `.json.gz` manual.
- Aplicar as regras da skill `privacy-guard` em toda agregação publicada.

## Downloader

- Fazer `HEAD` e comparar `ETag`/`Last-Modified` com `data/estado.json`.
- Baixar apenas anos novos ou alterados; suportar backfill de 2022 até o ano atual via `workflow_dispatch`.
- Usar timeout, retry e validação de tamanho.
- Calcular SHA-256 e registrar URL, cabeçalhos, data da extração e período coberto.
- Nunca commitar XLSX bruto, usar Git LFS ou publicar os brutos em GitHub Releases; manter apenas metadados e hashes.

## Validações e anomalias

- Validar esquema de colunas e tipos antes de processar.
- Detectar queda/aumento brusco de registros e aumento anormal de coordenadas inválidas.
- Detectar ausência de avanço na data máxima coberta.
- Detectar alteração inesperada em arquivo de ano histórico.
- Em anomalia crítica ou alteração histórica, falhar o job e abrir issue com resumo para revisão manual (mediante regras do workflow).
- Testar cada cenário com dados/fixtures simulados.

## Qualidade e testes

- Criar fixtures pequenas, sintéticas/anonimizadas, representando São Carlos.
- Testar normalização de datas, categorias, bairros, H3, geração dos JSONs e reconciliação de totais.
- Testar que nenhum dado proibido aparece nos arquivos públicos.
- Manter o pipeline reproduzível e capaz de rodar em CI sem download real quando usando fixtures.
