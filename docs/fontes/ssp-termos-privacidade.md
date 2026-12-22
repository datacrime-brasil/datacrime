# SSP-SP: termos de uso, dados abertos e privacidade (verificação)

- **Data da verificação:** 2026-12-18.
- **Escopo:** verificar termos de uso, política de privacidade e regras de dados abertos da SSP-SP aplicáveis ao uso dos microdados `SPDadosCriminais_{ANO}.xlsx`.
- **Aviso:** este documento registra fontes públicas e uma leitura de risco; não é parecer jurídico. Em caso de conflito ou dúvida, prevalecem os termos oficiais da SSP-SP e a legislação aplicável.

## 1. Fontes consultadas

| Fonte | URL | O que foi encontrado |
|---|---|---|
| Página “Privacidade e Proteção de Dados - LGPD” da SSP | https://www.ssp.sp.gov.br/canais-de-comunicacao/privacidade-e-protecao-de-dados | A SSP declara tratar dados pessoais conforme a **LGPD (Lei nº 13.709/2018)**, a **Deliberação Normativa CGGDIESP-1, de 30/12/2021**, a **Política Estadual de Privacidade e Tratamento de Dados Pessoais** e a **Resolução SSP nº 54, de 25/08/2023**. |
| Página “Dados Abertos” e **Plano de Dados Abertos (PDA) 2025–2027** | https://www.ssp.sp.gov.br/transparencia/dados-abertos e https://www.ssp.sp.gov.br/assets/download/Dados_Abertos.pdf | O PDA segue o **Decreto Estadual nº 68.769/2024** e a **Resolução CGE nº 14/2024**, visa “acesso amplo e irrestrito a informações de interesse público, ressalvadas as hipóteses legais de sigilo” e prevê **estímulo à reutilização dos dados** pela sociedade civil, imprensa, academia e setor privado, observadas a LGPD e a proteção de dados pessoais. |
| Página de transparência da SSP | https://www.ssp.sp.gov.br/transparenciassp/Default.aspx | Portal de transparência; não foi localizado link de “Termos de Uso” ou licença de reutilização para os microdados. |
| Catálogo `spDados.json` / página SPDados | https://www.ssp.sp.gov.br/assets/estatistica/spdados/spDados.json | Lista os arquivos de download (na verificação, apenas 2022 e 2023 no JSON; os arquivos diretos de 2022–2026 foram baixados e auditados nas issues #2–#4). Não há termo de licença no JSON. |
| Termos de apps específicos | https://www.ssp.sp.gov.br/politica-privacidade/default.html e https://www.ssp.sp.gov.br/politica-privacidade/default-spmulher.html | São termos de uso/privacidade dos aplicativos **Muralha Connect** e **SPMulher**, não do portal de dados estatísticos. Não foram tratados como licença dos XLSX. |

## 2. Pontos relevantes da política da SSP

A página de privacidade da SSP transcreve o **art. 31 da Lei nº 12.527/2011 (LAI)**, aplicável ao acesso a históricos de boletins de ocorrência:

- o tratamento de informações pessoais deve respeitar intimidade, vida privada, honra e imagem;
- a divulgação a terceiros depende de previsão legal ou consentimento expresso, salvo as exceções do § 3º;
- entre as exceções está a **realização de estatísticas e pesquisas científicas de evidente interesse público ou geral, previstos em lei, sendo vedada a identificação da pessoa a que as informações se referirem**;
- o § 2º responsabiliza quem obtiver acesso às informações por seu **uso indevido**.

O Plano de Dados Abertos reforça a reutilização dos dados, mas **ressalva expressamente as hipóteses legais de sigilo e a proteção de dados pessoais/LGPD**.

## 3. Lacuna encontrada

**Não foi localizado um documento explícito de “Termos de Uso” nem uma licença aberta (por exemplo, Creative Commons) específica para os arquivos `SPDadosCriminais_{ANO}.xlsx`.**

Portanto, não é possível afirmar que exista autorização irrestrita de redistribuição do microdado bruto. A postura adotada pelo projeto é conservadora:

- os XLSX brutos **não são versionados nem redistribuídos** pelo site;
- o repositório contém apenas auditorias agregadas, dicionários e, futuramente, JSONs públicos agregados/suprimidos;
- a fonte SSP-SP e a data de extração serão creditadas na metodologia;
- o site não se apresenta como oficial nem como substituto das estatísticas da SSP.

## 4. Alinhamento do projeto com as diretrizes verificadas

| Diretriz / risco | Situação do projeto |
|---|---|
| Não identificar pessoas | Regra central da #6: sem endereços, coordenadas exatas, números de BO ou registros individuais; categorias sensíveis nunca por célula/bairro; supressão mínima de 4/10 (política v3). |
| Uso estatístico sem identificação | O site publica apenas contagens agregadas; a pesquisa/estatística é compatível com a exceção do art. 31, § 3º, II, da LAI, sem que isso seja tratado como salvo-conduto automático. |
| Finalidade e boa-fé (LGPD art. 7º, § 3º) | Finalidade declarada: transparência e visualização agregada de registros de segurança pública; sem finalidade comercial atual. |
| Dados abertos/reutilização | O PDA estimula reutilização; o projeto contribui com derivados agregados e atribuição à fonte. |
| Licença explícita | **Não localizada**; por isso não redistribuir XLSX bruto e manter postura conservadora. |
| Responsabilização por uso indevido | Mitigada pela supressão no conteúdo, ausência de microdados e linguagem neutra. |

## 5. Ações antes do lançamento (Fase 5 / issue #46)

- [ ] Publicar página de **Metodologia e Fontes** com link para os arquivos originais da SSP-SP, data da extração, limitações e aviso de que os dados não medem risco real.
- [ ] Incluir aviso de que o site é independente e não possui vínculo/endosso da SSP-SP.
- [ ] Revalidar os links e a existência de termos de uso/licença antes do lançamento e registrar a data da nova verificação.
- [ ] Se necessário, solicitar esclarecimento à SSP/Ouvidoria sobre condições de reutilização dos microdados; arquivar a resposta no repositório.
- [ ] Não redistribuir XLSX bruto nem incorporar microdados em releases sem autorização/licença explícita.
- [ ] Revisar novamente a política de privacidade em caso de monetização, mudança de finalidade ou nova fonte de dados.

## 6. Referências legais citadas

- Lei nº 13.709/2018 (LGPD), em especial arts. 7º, § 3º; 12 e 42.
- Lei nº 12.527/2011 (LAI), art. 31.
- Decreto Estadual nº 68.769/2024 e Resolução CGE nº 14/2024 (Política de Dados Abertos do Estado de São Paulo).
- Deliberação Normativa CGGDIESP-1/2021 e Resolução SSP nº 54/2023 (governança de dados e privacidade na SSP-SP).
