# Dicionário de naturezas, categorias e tipos de local (Fase 0 — issue #5)

- **Escopo:** mapear todas as naturezas e tipos de local presentes nos microdados de São Carlos (2022–2026), definir categorias estáveis, sinalizar categorias sensíveis e versionar o dicionário consumível pelo pipeline/site.
- **Data da extração:** 2026-12-16 (UTC); dicionário consolidado em 2026-12-18.
- **Fonte dos valores:** `NATUREZA_APURADA`, `RUBRICA` e `DESCR_TIPOLOCAL` dos XLSX auditados na #2; filtro de São Carlos pelo código IBGE `3548906`.
- **Arquivo versionado:** `data/dicionario.json` (versão 1).
- **Privacidade:** este documento e o JSON não contêm registros individuais, coordenadas exatas nem contagens de células; apenas nomes de campos, valores categóricos e regras. A classificação de sensibilidade segue a skill `privacy-guard` e será formalizada na issue #6.

## 1. Naturezas encontradas e normalização

Foram encontrados **26 valores distintos** de `NATUREZA_APURADA` em São Carlos no período. Quatro pares são apenas variantes de grafia do mesmo conceito (acentos, hífen/travessão):

| Valor(es) original(is) | Natureza canônica (`id`) | Categoria |
|---|---|---|
| `FURTO - OUTROS` | `furto_outros` | `furtos` |
| `FURTO DE VEÍCULO` | `furto_veiculo` | `furtos` |
| `FURTO DE CARGA` | `furto_carga` | `furtos` |
| `ROUBO - OUTROS` | `roubo_outros` | `roubos` |
| `ROUBO DE VEÍCULO` | `roubo_veiculo` | `roubos` |
| `ROUBO DE CARGA` | `roubo_carga` | `roubos` |
| `LESÃO CORPORAL DOLOSA` | `lesao_corporal_dolosa` | `contra_pessoa` |
| `LESÃO CORPORAL CULPOSA - OUTRAS` / `LESÃO CORPORAL CULPOSA – OUTRAS` | `lesao_corporal_culposa_outras` | `contra_pessoa` |
| `LESÃO CORPORAL CULPOSA POR ACIDENTE DE TRÂNSITO` | `lesao_corporal_culposa_transito` | `transito` |
| `TRÁFICO DE ENTORPECENTES` / `TRAFICO DE ENTORPECENTES` | `trafico_entorpecentes` | `drogas` |
| `APREENSÃO DE ENTORPECENTES` | `apreensao_entorpecentes` | `drogas` |
| `PORTE DE ENTORPECENTES` | `porte_entorpecentes` | `drogas` |
| `PORTE DE ARMA` | `porte_arma` | `armas` |
| `ESTUPRO` | `estupro` | `crimes_sexuais` |
| `ESTUPRO DE VULNERÁVEL` | `estupro_vulneravel` | `crimes_sexuais` |
| `HOMICÍDIO DOLOSO` | `homicidio_doloso` | `homicidios` |
| `TENTATIVA DE HOMICÍDIO` / `TENTATIVA DE HOMICIDIO` | `tentativa_homicidio` | `homicidios` |
| `HOMICÍDIO CULPOSO POR ACIDENTE DE TRÂNSITO` / `HOMICIDIO CULPOSO POR ACIDENTE DE TRANSITO` | `homicidio_culposo_transito` | `homicidios` |
| `HOMICÍDIO CULPOSO OUTROS` | `homicidio_culposo_outros` | `homicidios` |
| `LESÃO CORPORAL SEGUIDA DE MORTE` | `lesao_corporal_seguida_morte` | `homicidios` |
| `LATROCÍNIO` | `latrocinio` | `latrocinio` |
| `EXTORSÃO MEDIANTE SEQUESTRO` | `extorsao_mediante_sequestro` | `extorsao_sequestro` |

Resultado: **22 naturezas canônicas** mapeadas, uma entrada de fallback `nao_classificado` (23 entradas em `naturezas`) e **26 entradas no mapa de valores originais** (`mapeamentoNaturezas` no JSON). Todos os valores encontrados nos cinco anos têm destino explícito; qualquer valor novo ou desconhecido cai no fallback `nao_classificado` (sem imputação).

## 2. Categorias e sinalização de sensibilidade

As categorias foram agrupadas em famílias legíveis e estáveis:

| Categoria (`id`) | Nome | Sensível? | Naturezas incluídas |
|---|---|:---:|---|
| `furtos` | Furtos | Não | `furto_outros`, `furto_veiculo`, `furto_carga` |
| `roubos` | Roubos | Não | `roubo_outros`, `roubo_veiculo`, `roubo_carga` |
| `contra_pessoa` | Contra a pessoa | Não | `lesao_corporal_dolosa`, `lesao_corporal_culposa_outras` |
| `transito` | Trânsito | Não | `lesao_corporal_culposa_transito` |
| `drogas` | Drogas | Não | `trafico_entorpecentes`, `apreensao_entorpecentes`, `porte_entorpecentes` |
| `armas` | Armas | Não | `porte_arma` |
| `crimes_sexuais` | Crimes sexuais | **Sim** | `estupro`, `estupro_vulneravel` |
| `homicidios` | Homicídios e tentativas | **Sim** | `homicidio_doloso`, `tentativa_homicidio`, `homicidio_culposo_transito`, `homicidio_culposo_outros`, `lesao_corporal_seguida_morte` |
| `latrocinio` | Latrocínio | **Sim** | `latrocinio` |
| `violencia_domestica` | Violência doméstica | **Sim** | subcaso especial via `RUBRICA` (ver abaixo) |
| `extorsao_sequestro` | Extorsão mediante sequestro | **Sim** | `extorsao_mediante_sequestro` |
| `nao_classificado` | Não classificado | **Sim** (conservador) | fallback para naturezas não reconhecidas |

### 2.1 Regras especiais de sensibilidade

- **Violência doméstica (`RUBRICA`):** a natureza `LESÃO CORPORAL DOLOSA` agrega casos gerais e um subcaso identificável pela rubrica `Lesão corporal (art 129 § 9º)`. A regra `violencia_domestica_art129_9` no JSON marca esse subcaso como categoria sensível `violencia_domestica` (`RUBRICA` contém `129 § 9`), sem remover o restante de `LESÃO CORPORAL DOLOSA` de `contra_pessoa`.
- **Feminicídio:** os registros com rubrica/conduta de feminicídio aparecem sob `HOMICÍDIO DOLOSO` ou `TENTATIVA DE HOMICÍDIO`, ambas já incluídas na categoria sensível `homicidios`. Não foi criada categoria separada para evitar fragmentação e risco de contagem pequena.
- **Fallback conservador:** `nao_classificado` é sinalizado como sensível para que naturezas novas/desconhecidas não sejam publicadas por célula/bairro antes de revisão manual.
- A lista acima é a **proposta da Fase 0**; a aprovação formal e as regras de publicação/supressão por categoria ficam na issue #6.

## 3. Tipos de local

- `DESCR_TIPOLOCAL` tem **30 valores distintos** nos anos em que existe.
- Disponibilidade por ano: **ausente em 2022, 2023 e 2024**; presente em todos os registros de **2025 e 2026** (2026 parcial até outubro).
- Os 30 valores foram normalizados para IDs estáveis em `mapeamentoTiposLocal` (ex.: `Via Pública` → `via_publica`, `Residência` → `residencia`, `Comércio e Serviços` → `comercio_servicos`, `Estabelecimento de Ensino` → `estabelecimento_ensino`).
- O JSON traz a lista completa em `tiposLocal` e o mapa `mapeamentoTiposLocal`; valores nulos, vazios, desconhecidos ou ausentes caem em `nao_classificado`, sem imputação.
- **Decisão de escopo:** `DESCR_SUBTIPOLOCAL` tem 238 valores distintos com muitas variantes de grafia e não foi usado para preencher `DESCR_TIPOLOCAL` em 2022–2024. Derivar o tipo de local a partir do subtipo seria uma inferência não oficial; por isso, nesses anos o `tipoLocalId` será `nao_classificado` até que exista uma regra aprovada específica.

## 4. Como o pipeline deve usar o dicionário

1. Carregar `data/dicionario.json` como fonte única de categorias, naturezas e tipos de local.
2. Normalizar `NATUREZA_APURADA` por igualdade exata contra `mapeamentoNaturezas`; se não houver correspondência, usar `fallback.naturezaId`/`categoriaId`.
3. Aplicar as `regrasEspeciais` **após** a classificação por natureza: para `RUBRICA` contendo `129 § 9`, reclassificar a categoria/sensibilidade para `violencia_domestica`.
4. Classificar `DESCR_TIPOLOCAL` por `mapeamentoTiposLocal`; se ausente/desconhecido, usar `nao_classificado`.
5. Verificar a flag `sensivel` da categoria antes de gerar `celulas`, `bairros` e `recortesAmplos`; categorias sensíveis só podem ir para totais municipais ou recortes amplos pré-agregados, conforme `privacy-guard`.
6. Ao encontrar valor novo em `NATUREZA_APURADA` ou `DESCR_TIPOLOCAL`, falhar/alertar o pipeline e exigir atualização versionada do dicionário — não classificar silenciosamente.

## 5. Validação realizada

- Todos os 26 valores originais de `NATUREZA_APURADA` encontrados em 2022–2026 estão em `mapeamentoNaturezas`.
- Todos os 30 valores originais de `DESCR_TIPOLOCAL` encontrados em 2025–2026 estão em `mapeamentoTiposLocal`.
- O total de linhas por ano usado na validação: 6.004 (2022), 5.649 (2023), 5.331 (2024), 4.984 (2025) e 3.941 (2026 parcial).
- `data/dicionario.json` é JSON válido e versionado (`versao: 1`).

## 6. Critérios de aceite da issue #5

- [x] Dicionário de categorias e tipos de local versionado.
- [x] Mapeamento de todas as naturezas encontradas, incluindo fallback para não classificadas.
- [x] Categorias sensíveis sinalizadas explicitamente.
