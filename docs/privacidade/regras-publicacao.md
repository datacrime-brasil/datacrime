# Regras de privacidade, publicação e supressão (Fase 0 — issue #6)

- **Status:** versão 3 — **aprovada pelo desenvolvedor em 2026-12-22** (`statusAprovacao: "aprovado"` em `data/politica-privacidade.json`).
- **Data:** 2026-12-22 (versão 1 aprovada em 2026-12-18; versão 2 incorporou a decisão da #7 sobre `bairroId = nao_classificado` no cubo `bairros`; versão 3 reduz os limiares de células e bairros de 5 para 4, mantendo categorias sensíveis em 10 e a proibição de sensíveis em recortes sub-municipais).
- **Escopo:** definir o que pode ser gravado nos arquivos públicos, os limiares de supressão, as categorias sensíveis e os critérios verificáveis para testes automatizados de privacidade no ETL/cliente/CSV.
- **Documento irmão:** `data/politica-privacidade.json` (política legível por máquina, consumida pelo pipeline e pelos testes).
- **Dependências:** `data/dicionario.json` (#5), a skill `privacy-guard` e `references/publication-matrix.md` continuam normativos; em caso de conflito, aplica-se a regra mais restritiva.

## 1. Lista fechada de categorias sensíveis

A lista abaixo fecha a classificação da Fase 0 e deve coincidir com `data/politica-privacidade.json → categoriasSensiveis` e com a flag `sensivel` de `data/dicionario.json`:

| Categoria (`id`) | Motivo / conteúdo |
|---|---|
| `crimes_sexuais` | Estupro e estupro de vulnerável. |
| `homicidios` | Homicídio doloso, tentativa de homicídio, homicídio culposo (trânsito e outros), lesão corporal seguida de morte; cobre também feminicídio quando registrado em `RUBRICA`/`DESCR_CONDUTA`. |
| `latrocinio` | Latrocínio. |
| `violencia_domestica` | Subcaso de violência doméstica identificado pela regra `RUBRICA` contém `129 § 9` (art. 129, § 9º). |
| `extorsao_sequestro` | Extorsão mediante sequestro. |
| `nao_classificado` | Fallback conservador para naturezas não reconhecidas; não pode ser publicado por célula/bairro até revisão manual. |

Categorias **não sensíveis** (podem ser publicadas por célula/bairro diário, respeitado o limiar de 4): `furtos`, `roubos`, `contra_pessoa` (lesão corporal dolosa fora do subcaso de violência doméstica e lesão corporal culposa - outras), `transito`, `drogas`, `armas`.

Observações:

- **Feminicídio** não é uma categoria separada; os registros aparecem sob naturezas de homicídio/tentativa e já estão protegidos pela categoria sensível `homicidios`.
- **Violência doméstica** é aplicada como regra especial após a classificação por natureza (`data/dicionario.json → regrasEspeciais`). Casos que não tragam a rubrica específica permanecem em `contra_pessoa`; essa limitação dos dados deve constar da metodologia.
- Qualquer nova natureza/categoria deve atualizar o dicionário e esta política (novo `versao`) antes de ser publicada. Valor desconhecido cai em `nao_classificado`, que é sensível.

## 2. Cubos públicos permitidos

Os arquivos públicos (`public/data/AAAA.json`, `public/data/indice.json`) só podem conter os cubos abaixo. Os esquemas são a lista fechada de chaves de cada registro.

| Cubo | Esquema (compacto) | Categorias | Geografia / tempo | Supressão obrigatória |
|---|---|---|---|---|
| `totaisMunicipio` | `[diaDoAno, categoriaId, total]` | **Todas** (inclusive sensíveis) | Município / diário | Categoria sensível com `total < 10`: **omitir** a entrada. Categoria não sensível: publicar conforme matriz. |
| `celulas` | `[diaDoAno, celulaId, categoriaId, tipoLocalId, total]` | **Somente não sensíveis** | Célula H3 resolução **≥ 9** / diário | Qualquer entrada com `total < 4`: **omitir**. Categoria sensível: **nunca gerar**. |
| `bairros` | `[diaDoAno, bairroId, categoriaId, total]` | **Somente não sensíveis** | Bairro / diário | Qualquer entrada com `total < 4`: **omitir**. Categoria sensível: **nunca gerar**. Excluir `bairroId = nao_classificado`. |
| `recortesAmplos` | `[mes, categoriaId, total]` | **Somente sensíveis** | Município / mensal | Qualquer entrada com `total < 10`: **omitir**. Sem recorte geográfico sub-municipal. |

Regras de interpretação:

1. **Supressão no conteúdo:** as entradas abaixo do limiar não são gravadas nos JSONs públicos. Não basta esconder na interface.
2. **Omissão, não zero:** uma entrada suprimida ou um dia sem cobertura não é gravado como `0`. A UI deve distinguir ausência/supressão de zero e nunca preencher lacunas.
3. **Sem detalhamento derivado:** não publicar tabelas de células/bairros que permitam recuperar uma entrada suprimida (por exemplo, categórico ou por tipo de local com total < 4). Se uma agregação derivada resultar em < 4, ela também é omitida.
4. **Recortes amplos:** para categorias sensíveis, o único recorte sub-anual público é `recortesAmplos` mensal municipal com mínimo 10; além dos `totaisMunicipio` diários, também com mínimo 10. Não há célula nem bairro para sensíveis.
5. **Limiares:** célula/bairro = **4**; categoria sensível = **10** (tanto em `totaisMunicipio` diário quanto em `recortesAmplos` mensal).
6. **Fallback de bairro:** entradas com `bairroId = nao_classificado` são excluídas do cubo `bairros` e não aparecem em ranking/tabela (#7); esses registros permanecem nos totais municipais e na metadata de cobertura, quando publicáveis.

## 3. Dados e campos proibidos

Nunca podem aparecer em arquivos públicos, CSV, API estática ou qualquer detalhe de interface:

- coordenadas exatas (`LATITUDE`, `LONGITUDE`) ou geometries de pontos individuais;
- endereços, logradouros e números (`LOGRADOURO`, `NUMERO_LOGRADOURO`);
- registros individuais, base bruta, linhas de XLSX e identificadores de boletim (`NUM_BO`, `ANO_BO`);
- colunas internas/descritivas (`NOME_*`, `DATA_*`, `HORA_*`, `DESC_*`, `RUBRICA`, `DESCR_CONDUTA`, `NATUREZA_APURADA`, `BAIRRO` como texto livre);
- qualquer categoria sensível em `celulas` ou `bairros`;
- qualquer contagem abaixo do limiar aplicável, mesmo em CSV, tooltip, tabela ou ranking;
- dados suprimidos em exportações CSV ou qualquer recurso de download.

O JSON anual deve usar apenas as chaves de topo permitidas (`versao`, `ano`, `cobertura`, `totaisMunicipio`, `celulas`, `bairros`, `recortesAmplos`) e os IDs de dicionário/geometria; qualquer campo novo exige atualização desta política e dos testes.

## 4. Metadados, cobertura e linguagem

- O filtro público usa `DATA_OCORRENCIA_BO` (data do fato), intervalo inclusivo e timezone `America/Sao_Paulo`; `DATA_REGISTRO`/`DATA_COMUNICACAO_BO` e competência estatística não entram no filtro público.
- `indice.json` e metadados devem informar `dataExtracao`, cobertura disponível, último dia coberto e aviso de dados preliminares; ver `docs/auditoria/fase-0-datas.md`.
- A metodologia deve informar a cobertura de coordenadas (64,2%–69,8%) e que registros sem coordenada válida ficam fora do mapa, mas permanecem nos totais municipais.
- Textos devem usar linguagem neutra (“registros por área”, “mais registros”), nunca “risco”, “mais perigoso” ou ranking de periculosidade.
- Exportação CSV, quando implementada, usa exclusivamente os cubos públicos já suprimidos e reaplica os limiares como defesa em profundidade; não exporta microdados.

## 5. Critérios verificáveis para testes automatizados

Os testes do pipeline devem falhar (fail closed) se qualquer critério abaixo for violado. IDs correspondem a `data/politica-privacidade.json → criteriosDeTeste`.

| ID | Critério verificável | Onde testar |
|---|---|---|
| `T-PRIV-01` | Nenhum JSON público contém chave ou valor das colunas brutas proibidas (coordenadas, logradouro, BO, etc.). | Teste de schema/varredura dos JSONs gerados. |
| `T-PRIV-02` | Nenhuma categoria de `categoriasSensiveis` aparece em `celulas` ou `bairros`. | Teste de geração + validação do JSON. |
| `T-PRIV-03` | Toda entrada de `celulas` tem `total >= 4`; fixtures com 1–3 são omitidas e com 4 são mantidas. | Teste unitário do ETL + fixture sintética. |
| `T-PRIV-04` | Toda entrada de `bairros` tem `total >= 4`; fixtures com 1–3 são omitidas e com 4 são mantidas. | Teste unitário do ETL + fixture sintética. |
| `T-PRIV-05` | Entradas sensíveis em `totaisMunicipio` e `recortesAmplos` têm `total >= 10`; 1–9 são omitidas e 10 é mantida. | Teste unitário + fixture sintética. |
| `T-PRIV-06` | Todo `categoriaId` existe em `data/dicionario.json` e a flag `sensivel` coincide com as duas fontes. | Teste de contrato dicionário × política. |
| `T-PRIV-07` | Dias/meses sem cobertura não aparecem como `total 0`; cobertura e data de extração estão em metadados. | Teste de JSON + teste de UI. |
| `T-PRIV-08` | CSV/detalhes da UI usam apenas cubos públicos suprimidos e não exibem contagens abaixo dos limiares. | Testes de UI/Playwright e de exportação. |
| `T-PRIV-09` | Natureza/tipo de local desconhecidos caem em `nao_classificado` e são tratados como sensíveis. | Teste unitário de classificação. |
| `T-PRIV-10` | IDs de categoria, tipo de local, célula H3 (resolução >= 9) e bairro são válidos e referenciam os dicionários/geometrias oficiais. | Teste de integridade dos JSONs. |
| `T-PRIV-11` | Nenhuma entrada do cubo `bairros` usa `bairroId = nao_classificado`; esses registros permanecem apenas em `totaisMunicipio` e na metadata de cobertura. | Teste de geração + validação do JSON e fixture sintética. |

Critérios adicionais de teste interno (não publicados):

- Fixtures sintéticas pequenas devem cobrir contagens exatamente nos limiares (3/4 e 9/10), categorias sensíveis e não sensíveis, valores desconhecidos e dias sem cobertura.
- A reconciliação interna (antes da supressão) deve garantir que a soma dos cubos internos bate com os totais do ETL; nos arquivos públicos, a soma dos cubos suprimidos pode ser menor que o total municipal — o teste deve verificar que nunca é maior e que a diferença não expõe contagens suprimidas.
- Testes de privacidade devem rodar em CI (pytest) sem baixar XLSX real; Playwright verifica a UI quando existir.

## 6. Regras de operação e auditoria

- O ETL deve **falhar** se: categoria desconhecida não estiver no fallback; alguma categoria sensível aparecer em `celulas`/`bairros`; alguma entrada de `bairros` usar `bairroId = nao_classificado`; algum total violar limiar; alguma coluna proibida for incluída no JSON; o dicionário e a política estiverem dessincronizados.
- Qualquer mudança de limiar, lista de categorias sensíveis ou formato de cubo exige nova versão de `data/politica-privacidade.json`/`data/dicionario.json`, atualização deste documento e dos testes.
- Exceções ou decisões específicas devem ser registradas na metodologia e no changelog do projeto.
- Os arquivos públicos não podem conter `null` ou `0` usados para mascarar supressão; a omissão da entrada é a representação de supressão.
- A verificação de termos de uso, dados abertos e privacidade da SSP-SP está registrada em `docs/fontes/ssp-termos-privacidade.md`; não há licença explícita localizada para redistribuição do XLSX bruto, que permanece fora do repositório.

## 7. Critérios de aceite da issue #6

- [x] Documento de regras de publicação e supressão aprovado pelo desenvolvedor.
- [x] Lista de categorias sensíveis fechada.
- [x] Critérios verificáveis para testes automatizados de privacidade.

**Aprovação:** documento e política aprovados em 2026-12-18 (versão 1), atualizados em 2026-12-21 (versão 2) e 2026-12-22 (versão 3); `statusAprovacao: "aprovado"` registrado em `data/politica-privacidade.json`.
