# Bairros: fontes de polígonos, normalização de nomes e decisão para o MVP (Fase 0 — issue #7)

- **Data:** 2026-12-18.
- **Escopo:** avaliar bases de polígonos de bairros de São Carlos, analisar o campo `BAIRRO` dos microdados SSP-SP (2022–2026), definir o dicionário inicial de normalização e decidir se o MVP terá mapa coroplético completo.
- **Fonte dos dados criminais:** XLSX anuais da SSP-SP já auditados nas issues #2–#6, filtrados por São Carlos (`CD_IBGE`/`COD IBGE` = `3548906`).
- **Arquivo versionado:** `data/bairros.json` (versão 1).
- **Privacidade:** somente estatísticas agregadas; nenhum registro individual, endereço ou contagem por bairro/dia é publicado nesta auditoria.

## 1. Avaliação das fontes de polígonos

| Fonte | O que foi verificado | Resultado |
|---|---|---|
| **IBGE — Malha de Bairros do Censo 2022** | Download de `SP_bairros_CD2022.zip` (malha oficial estadual; 2.170 feições) e busca pelo código municipal `3548906` | **Não possui São Carlos.** A cidade não tem Lei de Abairramento, então não enviou bairros oficiais ao IBGE. |
| **Prefeitura de São Carlos — SigaSC / Habitação** | Consulta ao manual do SigaSC e à página de mapas/loteamentos da Prefeitura; tentativa de acesso ao portal `geo.saocarlos.sp.gov.br` e a endpoints WFS/GeoServer | O manual confirma que **São Carlos não possui legislação de abairramento**; a referência municipal é o conceito de **loteamento** (316 loteamentos/parcelamentos cadastrados). Há mapas em PDF (“Ruas e Bairros”, plantas de loteamentos) e a camada SigaSC “Parcelamentos / Loteamentos”, mas **não foi possível obter uma camada vetorial pública** (acesso ao portal e a `/geoserver/` retornou timeout nas tentativas; não foi identificado download aberto GeoJSON/WFS). |
| **OpenStreetMap (OSM)** | Consulta Overpass API para `place=suburb|neighbourhood|quarter` e `boundary=administrative` com `admin_level=10` na área de São Carlos | Foram retornados **469 elementos**: **253 polígonos** (242 `way` fechados + 11 relações), com **248 nomes distintos**, além de 216 pontos de lugar; apenas **2 relações** têm `boundary=administrative` + `admin_level=10`. Cobertura desigual e limites aproximados/colaborativos (licença ODbL, exige atribuição). |

### 1.1 Cobertura do OSM em relação aos dados da SSP

Após a normalização inicial dos nomes (seção 3):

- **24.170 de 25.909 registros (93,29%)** foram mapeados para **245 bairros/localidades canônicas**.
- Desses registros mapeados, **13.241 (54,78%)** têm nome canônico com correspondência exata a um nome de polígono do OSM; isso representa **51,11% de todos os registros** de São Carlos.
- **168 dos 245 bairros canônicos** têm polígono OSM com nome equivalente exato.
- Bairros de grande volume **não têm polígono OSM** (ou têm apenas ponto), entre eles: **Centro**, **Cidade Aracy**, **Vila Prado**, **Vila Lutfalla**, **Jardim Lutfalla**, **CEAT**, **Parque Santa Felícia**, **Jardim Macarengo**, **Vila Monteiro**, **Vila Izabel**.
- O OSM também não cobre áreas rurais/distritos (ex.: `Zona Rural`) e possui polígonos predominantemente de condomínios/loteamentos fechados, com possível sobreposição e lacunas.

Conclusão da avaliação: **não existe hoje uma base oficial vetorial de bairros de São Carlos**; o IBGE não cobre o município, a Prefeitura não tem lei de abairramento e não disponibilizou camada vetorial aberta, e o OSM cobre apenas cerca da metade dos registros com polígonos de qualidade heterogênea.

## 2. Qualidade do campo `BAIRRO` na SSP

Resumo agregado de São Carlos (2022–2026; 2026 parcial até outubro):

- **Total de linhas:** 25.909.
- **Nulos/vazios:** 609 (2,35%); além disso, 226 linhas (0,87%) usam o texto literal `NULL`.
- **Valores distintos brutos:** 1.322 (incluindo nulos/vazios e `NULL`), com muitas variantes de caixa, acento, pontuação, abreviações (`JD`, `VL`, `PQ`, `CONJ`, `CH` etc.) e erros de digitação.
- Exemplos de variantes do mesmo lugar: `CENTRO` / `Centro` / `centro`; `VL PRADO` / `VILA PRADO` / `Vila Prado`; `JD PARASO` → `Jardim Paraíso`; `PQ ARNALD SCHIMID` → `Parque Arnold Schmidt`; `JD MACARENCO` → `Jardim Macarengo`.
- Também existem valores que não são bairros: `RURAL`, `ZONA RURAL`, `ÁREA RURAL`, `SAO CARLOS` (ambíguo), nomes de municípios vizinhos e glebas genéricas.

## 3. Dicionário inicial de bairros (`data/bairros.json`)

O dicionário versão 1 contém:

- **`fallback`**: `nao_classificado` / “Não classificado” para nulos, vazios, valores ambíguos, fora do município ou não reconhecidos.
- **`normalizacao`**: regras determinísticas — `trim`, caixa alta, remoção de acentos, remoção de pontuação, expansão de abreviações (`JD`→`JARDIM`, `VL`→`VILA`, `PQ`→`PARQUE`, `CONJ`/`CJ`→`CONJUNTO`, `RES`→`RESIDENCIAL`, etc.) e remoção de conectivos (`DE`, `DA`, `DO`, `DAS`, `DOS`, `E`).
- **`bairros`**: lista de **245 bairros/localidades canônicas** usadas no mapeamento, cada uma com `id` estável em minúsculas e `nome` de exibição.
- **`aliasPorChaveNormalizada`**: mapa de chaves normalizadas para IDs canônicos, incluindo aliases manuais para variantes frequentes e erros de digitação.
- **`mapeamentoValoresOriginais`**: mapa explícito de todos os **1.322 valores brutos observados** para um `id` canônico ou para `nao_classificado`.
- **`resumo`**: cobertura do mapeamento — **24.170 registros mapeados (93,29%)** e **1.739 em fallback (6,71%)**, sendo 609 nulos/vazios, 226 `NULL` literal e 904 de variantes raras/ambíguas.

Observações:

- Os nomes canônicos são **rótulos de normalização**, não limites oficiais nem denominação legal de bairros.
- `mapeamentoValoresOriginais` deve ser a primeira consulta do pipeline; `aliasPorChaveNormalizada` serve para variantes novas após aplicar as regras de normalização; se ainda não houver correspondência, usar `fallback.nao_classificado`.
- `Zona Rural`, `Água Vermelha` e `Santa Eudóxia` foram mantidas como localidades canônicas porque aparecem no campo `BAIRRO` da SSP, embora não sejam bairros urbanos.
- Nomes ambíguos (ex.: `SAO CARLOS`, `GLEBA`, `CDHU`, municípios vizinhos) permanecem em `nao_classificado` até validação manual ou atualização do dicionário.

## 4. Decisão para o MVP

**O MVP não terá mapa coroplético completo de bairros.**

Motivos:

1. Não há base oficial vetorial de bairros de São Carlos (IBGE ausente; Prefeitura sem Lei de Abairramento e sem vetor aberto obtido).
2. O OSM cobre apenas ~51% dos registros com polígonos de nome equivalente exato e deixa de fora bairros de grande volume (Centro, Cidade Aracy, Vila Prado, entre outros).
3. O campo `BAIRRO` da SSP tem 1.322 valores brutos e cobertura de normalização inicial de 93,29%; os 6,71% em fallback não têm localização confiável.
4. Um coroplético com cobertura parcial induziria o público a interpretar lacunas como “zero ocorrências”, contrariando a regra de não preencher ausências com zero.

**O que o MVP fará:**

- **Ranking/tabela por bairro** usando `data/bairros.json` e o cubo `bairros` definido na #6: somente categorias não sensíveis, agregadas por dia/bairro e suprimidas abaixo de 5 registros.
- O mapa geográfico principal continua sendo o **mapa de calor/hexágonos H3 resolução 9** (não depende de polígonos de bairros).
- Registrar em `bairros` apenas bairros canônicos mapeados; linhas com `bairroId = nao_classificado` são **excluídas do ranking/cubo de bairros** (permanecem nos totais municipais e na metadata de cobertura).
- A metodologia deve informar: cobertura do dicionário (93,29%), exclusão do fallback no ranking, ausência de polígonos oficiais e caráter aproximado dos nomes normalizados.

## 5. Plano de contingência para bairros sem polígono confiável

- **Agora (MVP):** ranking/tabela não dependem de polígono; todos os bairros mapeados e com contagem publicável (>= 5) entram igualmente na tabela, com aviso de que os nomes são normalizados e não há limites oficiais.
- **Se o mapa coroplético for retomado no futuro (Fase 3 / issue #28):**
  1. Solicitar à Prefeitura (SMHDU/DTI/SigaSC) a camada vetorial de **parcelamentos/loteamentos** em formato aberto (GeoJSON/GeoPackage/Shapefile), com autorização de uso e documentação da versão/data; essa é a fonte prioritária por ser municipal.
  2. Validar cobertura e limites contra o dicionário; só exibir no mapa polígonos de bairros com correspondência confiável.
  3. Bairros sem polígono confiável continuam apenas em tabela/lista (“sem representação no mapa”), nunca com fronteira inventada ou aproximada sem aviso.
  4. Se o OSM for usado como camada complementar, exibir cobertura parcial, atribuição ODbL e aviso de limites aproximados; não usar para preencher lacunas oficiais.
- Qualquer fonte nova deve passar pela #6 (privacidade, limiares e supressão) e atualizar `data/bairros.json` com nova versão.

## 6. Critérios de aceite da issue #7

- [x] Fonte de polígonos avaliada e decisão registrada.
- [x] Dicionário inicial de bairros documentado.
- [x] Plano de contingência definido para bairros sem polígono confiável.
