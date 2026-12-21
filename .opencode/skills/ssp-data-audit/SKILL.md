---
name: ssp-data-audit
description: Use ao baixar, inspecionar ou perfilar arquivos XLSX anuais da SSP-SP (Fase 0) para validar schema, datas, coordenadas, naturezas e cobertura sem versionar dados brutos.
---

# SSP Data Audit

Fluxo para investigar os microdados criminais georreferenciados da SSP-SP antes de construir o pipeline e o site. As regras do `AGENTS.md` continuam obrigatórias; não faça push, mutações remotas ou contornos da ai-jail.

## Fonte

- Microdados: `https://www.ssp.sp.gov.br/assets/estatistica/transparencia/spDados/SPDadosCriminais_{ANO}.xlsx`
- Estatísticas mensais oficiais (conferência de sanidade): `https://www.ssp.sp.gov.br/estatistica/dados-mensais`
- Não usar sites de terceiros nem notícias como fonte dos dados.

## Onde trabalhar

- Baixe e processe os XLSX **fora do repositório**, em diretório temporário como `/home/vini/tmp/opencode/ssp/`.
- Nunca commite XLSX bruto, objetos Git LFS, amostras sensíveis ou coordenadas exatas.
- Não publicar os XLSX brutos em GitHub Releases nem em armazenamento público (sem licença explícita de redistribuição; ver `docs/fontes/ssp-termos-privacidade.md`); no repositório entram apenas URL, `ETag`, `Last-Modified`, tamanho, SHA-256, data da extração e período coberto.
- Fixtures para testes devem ser sintéticas ou anonimizadas e pequenas.

## Fluxo de auditoria

1. Antes de baixar um arquivo grande, faça `HEAD` quando possível e registre `ETag`, `Last-Modified`, tamanho e URL.
2. Baixe para o diretório temporário e calcule SHA-256.
3. Inspecione com Python + Polars/calamine; comece por schema, tipos de colunas e uma amostra pequena.
4. Filtre o município de São Carlos e registre quantos registros existem por ano.
5. Produza métricas agregadas por ano e categoria; não copie registros individuais para documentação.

## O que medir

- **Schema:** nomes reais, tipos e significado dos campos; diferenças entre anos.
- **Volume:** total de linhas e total de linhas de São Carlos por ano, mês e natureza.
- **Datas:** data do fato vs. data de registro; ausentes, inválidas, futuras, fora do ano do arquivo; defasagem de publicação; fuso horário.
- **Coordenadas:** válidas, ausentes, inválidas, duplicadas e fora do município; cobertura por ano e categoria.
- **Categorias:** lista de naturezas presentes em São Carlos e agrupamento proposto em famílias.
- **Tipos de local e bairros:** valores encontrados, variantes de escrita e necessidade de dicionário de normalização.

## Cuidados

- Existem categorias sensíveis (crimes sexuais, violência doméstica, homicídios, feminicídios, latrocínios etc.). Não exponha contagens pequenas nem registros identificáveis em notas, issues ou relatórios.
- Consulte a skill `privacy-guard` antes de publicar qualquer agregação ou exemplo.
- O ano corrente é atualizado periodicamente e anos anteriores podem ser revisados; registre data da extração e hash.
- A soma das naturezas pode não coincidir exatamente com a estatística oficial; trate a conferência com “Números sem Mistério” como verificação de sanidade.

## Entregáveis esperados

- Nota de auditoria com esquema real e riscos de mudança de layout.
- Métricas de qualidade de datas, coordenadas e categorias.
- Dicionário inicial de naturezas, categorias, tipos de local e bairros.
- Regras de validação de esquema e de anomalias para o pipeline.
