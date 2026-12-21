# Contrato de dados do pipeline (Fase 1)

Este documento fixa o contrato mínimo usado pelo pipeline Python e pelo site
estático. Regras de privacidade e supressão continuam definidas em
`data/politica-privacidade.json` (versão 2) e
`docs/privacidade/regras-publicacao.md`; em caso de conflito, prevalece a
política de privacidade.

## 1. Metadados de download — `data/estado.json`

Versionado no repositório; contém **apenas metadados**. Nenhum XLSX bruto é
armazenado no Git, em LFS ou em Releases.

```json
{
  "versao": 1,
  "atualizadoEm": "2026-12-21T12:00:00Z",
  "arquivos": {
    "2022": {
      "url": "https://www.ssp.sp.gov.br/assets/estatistica/transparencia/spDados/SPDadosCriminais_2022.xlsx",
      "etag": "\"1dd089460b65e61\"",
      "lastModified": "Tue, 30 Jun 2026 13:29:04 GMT",
      "tamanho": 199282273,
      "sha256": "<hex>",
      "extraidoEm": "2026-12-21T12:00:00Z",
      "periodoCoberto": {"inicio": "2022-01-01", "fim": "2022-12-31"}
    }
  },
  "revisoesPendentes": {}
}
```

- `periodoCoberto` no estado do downloader registra o período nominal do
  arquivo anual; a cobertura efetiva (ex.: 2026 parcial até outubro) é
  publicada em `public/data/indice.json`.
- Procedimento de download/verificação manual: `docs/fontes/ssp-download-verificacao.md`.
- Ano inalterado (`ETag`/`Last-Modified` iguais) não é baixado novamente.
- Ano histórico (`< ano corrente`) com metadados divergentes não é
  sobrescrito: entra em `revisoesPendentes` e exige revisão manual (`--permitir-historico`).
- A cópia local dos XLSX brutos fica em `.cache/ssp/` (ignorada pelo Git).

## 2. Registro normalizado interno (não publicado)

Cada linha de São Carlos é normalizada para:

| Campo lógico | Regra |
|---|---|
| `data` | `DATA_OCORRENCIA_BO` no calendário `America/Sao_Paulo` (data do fato). Nula/inválida é excluída dos agrupamentos por data e contabilizada em qualidade. |
| `ano_ocorrencia` | Ano da `data`; partição dos JSONs anuais é pelo ano da ocorrência, não pelo ano do arquivo de origem. |
| `dia_indice` | `diaDoAno` = dias inteiros desde `2022-01-01` (época fixa; ver `diaZero` no `indice.json`). |
| `categoria_id` | `NATUREZA_APURADA` via `data/dicionario.json`; regras especiais (`RUBRICA` contendo `129 § 9`) aplicadas depois; fallback `nao_classificado`. |
| `sensivel` | Categoria presente em `categoriasSensiveis` da política. |
| `tipo_local_id` | `DESCR_TIPOLOCAL` via dicionário; ausente/desconhecido/vazio em 2022–2024 = `nao_classificado`. |
| `bairro_id` | `mapeamentoValoresOriginais` e depois `aliasPorChaveNormalizada` de `data/bairros.json`; fallback `nao_classificado`. |
| `celula_id` | Célula H3 resolução 9 apenas para coordenadas numéricas, em faixa, diferentes de `(0,0)` e dentro da malha oficial do IBGE de São Carlos (`data/malha-sao-carlos.geojson`, obtida da API de malhas do IBGE com qualidade máxima em 2026-12-21). |

Cobertura pública: `2022-01-01` até a última data de ocorrência disponível;
registros fora da cobertura entram apenas na metadata de qualidade.

## 3. JSON anual público — `public/data/AAAA.json`

Chaves de topo permitidas: `versao`, `ano`, `cobertura`, `totaisMunicipio`,
`celulas`, `bairros`, `recortesAmplos`.

```json
{
  "versao": 1,
  "ano": 2022,
  "cobertura": {
    "inicio": "2022-01-01",
    "fim": "2022-12-31",
    "completo": true,
    "preliminar": false,
    "diasComDados": 3
  },
  "totaisMunicipio": [[0, "furtos", 5]],
  "celulas": [[0, "<idH3>", "furtos", "via_publica", 5]],
  "bairros": [[0, "centro", "furtos", 5]],
  "recortesAmplos": [["2022-03", "homicidios", 10]]
}
```

Os registros de cada cubo são arrays no formato:

- `totaisMunicipio`: `[diaDoAno, categoriaId, total]` — todas as categorias;
  categorias sensíveis com `total < 10` omitidas.
- `celulas`: `[diaDoAno, celulaId, categoriaId, tipoLocalId, total]` — somente
  categorias não sensíveis; `total >= 5`; H3 resolução >= 9.
- `bairros`: `[diaDoAno, bairroId, categoriaId, total]` — somente categorias
  não sensíveis; `total >= 5`; `bairroId = nao_classificado` excluído.
- `recortesAmplos`: `[mes, categoriaId, total]` — somente categorias sensíveis;
  `mes` no formato `AAAA-MM`; `total >= 10`; sem recorte geográfico.

`diaDoAno` é um inteiro de dias desde `2022-01-01` (época fixa). As listas são
ordenadas deterministicamente. Dias sem dados/entradas suprimidas não aparecem
como zero. Não há `null` para mascarar supressão.

## 4. Índice — `public/data/indice.json`

Contém a metadata consumida pelo site:

```json
{
  "versao": 1,
  "dataExtracao": "2026-12-16",
  "diaZero": "2022-01-01",
  "municipio": {"ibge": "3548906", "nome": "São Carlos"},
  "fonte": {"nome": "SSP-SP", "urlTemplate": "..."},
  "cobertura": {
    "inicio": "2022-01-01",
    "fim": "2026-10-31",
    "ultimoDiaDisponivel": "2026-10-31",
    "anos": ["2022", "2023", "2024", "2025", "2026"],
    "preliminar": true,
    "ultimoAno": 2026
  },
  "anos": {
    "2026": {
      "arquivo": "2026.json",
      "inicio": "2026-01-01",
      "fim": "2026-10-31",
      "completo": false,
      "preliminar": true
    }
  },
  "politicaPrivacidadeVersao": 2,
  "limiares": {"celula": 5, "bairro": 5, "categoriaSensivel": 10},
  "categorias": [],
  "tiposLocal": [],
  "bairros": [],
  "qualidadePorArquivo": {
    "2022": {
      "linhasOrigem": 0,
      "linhasSaoCarlos": 0,
      "registrosSemData": 0,
      "registrosForaCobertura": 0,
      "registrosComCoordenadaValida": 0
    }
  }
}
```

`categorias`, `tiposLocal` e `bairros` são os dicionários de exibição
provenientes de `data/dicionario.json` e `data/bairros.json`.
`qualidadePorArquivo` registra métricas agregadas de qualidade por arquivo de
origem. Contagens de fallback (`registrosNaturezaNaoClassificada` e
`registrosBairroNaoClassificado`) só são publicadas quando atingem os
respectivos limiares (10 e 5); abaixo disso são omitidas.

## 5. Privacidade e validação

Antes de gravar `public/data/AAAA.json`, o exporter valida o documento contra
`data/politica-privacidade.json` (fail closed): chaves permitidas, ausência de
colunas brutas/coordenadas, categorias sensíveis fora de `celulas`/`bairros`,
limiares 5/10, `bairroId = nao_classificado` excluído e IDs válidos. Os testes
automatizados seguem `T-PRIV-01..11`.

## 6. Regras de exibição no front-end e CSV

- Consumir somente os cubos públicos já suprimidos; a interface nunca recebe
  contagens abaixo dos limiares.
- Células e bairros com menos de **5** registros não existem nos cubos e não
  devem ser exibidos, exportados ou inferidos por diferença/combinação.
- Categorias sensíveis com menos de **10** registros não existem em
  `totaisMunicipio`/`recortesAmplos` e nunca aparecem em `celulas`/`bairros`.
- Categorias sensíveis só podem ser exibidas em totais municipais/mensais;
  nunca em mapas, células, bairros ou rankings.
- `bairroId = nao_classificado` não aparece em ranking/tabela de bairros.
- Dias/períodos sem cobertura não são preenchidos com zero; a UI mostra
  indisponibilidade/ausência.
- Exportações CSV (quando implementadas na #32) derivam exclusivamente dos
  cubos públicos suprimidos e reaplicam os limiares como defesa em
  profundidade, sem acessar dados internos do ETL.
- A interface deve explicar supressão e limiares de forma neutra, sem
  linguagem de risco.

Regras de bloqueio, esquema e anomalias (#14): `docs/pipeline/validacoes.md`.

Vulnerabilidades ou dúvidas de privacidade: não publicar; seguir a skill
`privacy-guard` e escalar para o desenvolvedor.
