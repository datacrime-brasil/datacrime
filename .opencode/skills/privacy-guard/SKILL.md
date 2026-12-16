---
name: privacy-guard
description: Use ao criar ou revisar ETL, agregações, schema de dados, arquivos em public/data, mapas, detalhes de célula/bairro ou exportação CSV para garantir privacidade, supressão e linguagem adequada.
---

# Privacy Guard

Aplique este checklist em qualquer mudança que possa alterar o que é publicado nos arquivos estáticos ou exibido na interface. As regras do `AGENTS.md` continuam obrigatórias; esta skill não autoriza escritas remotas nem contorna as limitações da ai-jail.

## Regra central

O JSON anual é público. A proteção de privacidade precisa estar no **conteúdo publicado**, não apenas na interface. Supressão feita só no cliente não protege os dados.

Consulte também `references/publication-matrix.md`.

## Antes de editar

1. Identifique se a mudança toca `public/data/`, ETL, schema, agregações, cliente, CSV, detalhes de célula/bairro ou mapas.
2. Verifique as decisões registradas nas issues da Fase 0 do Project #1 (categorias sensíveis, dicionários e regras de supressão).
3. Se uma categoria ainda não tiver sido classificada como sensível ou não sensível, **pare e peça decisão** ao desenvolvedor; não assuma.
4. Se a mudança tocar mais de uma camada (ex.: ETL + UI), verifique o fluxo ponta a ponta.

## Regras obrigatórias de publicação

- **Podem ser publicados por dia e por célula/bairro:** apenas dados de categorias não sensíveis, como furtos e roubos patrimoniais em geral, em contagens agregadas e sem coordenadas exatas.
- **Totais municipais diários:** permitidos para todas as categorias, incluindo sensíveis.
- **Categorias sensíveis:** apenas totais municipais diários e recortes amplos pré-agregados, já com supressão. Nunca em células, bairros pequenos, ruas ou mapas de pontos.
- **Categorias sensíveis conhecidas do plano:** crimes sexuais, violência doméstica, homicídios, feminicídios, latrocínios e outras definidas na Fase 0.
- **Nunca publicar:** coordenadas exatas, endereços, logradouros, registros individuais, base bruta, boletins individuais ou séries diárias de categorias sensíveis por célula/bairro.
- **Datas:** usar a data do fato; datas inicial e final são inclusivas; timezone `America/Sao_Paulo`; não preencher datas sem dados com zero.

## Limiares de exibição

- Células e bairros com **menos de 5 registros** não são exibidos.
- Categorias sensíveis com **menos de 10 registros** não são exibidas.
- Os limiares também devem ser aplicados em exportações CSV e nos detalhes/tabelas.
- Lembre que esses limiares são de exibição; a proteção efetiva vem do que é gravado nos arquivos públicos.

## Linguagem e apresentação

- Usar linguagem neutra: “registros por área”, “mais registros”, nunca “risco”, “mais perigoso” ou ranking de periculosidade de bairros/pessoas.
- Explicar que os dados são registros oficiais e não uma medida de risco real.
- Informar cobertura, último dia disponível, data da extração e possibilidade de dados preliminares.
- Quando houver poucos registros no recorte, exibir mensagem explicativa em vez de mapa vazio, sem expor contagens pequenas.

## Verificação antes de concluir

- [ ] A mudança não adiciona coordenadas exatas, endereços, logradouros ou base bruta em arquivos públicos.
- [ ] Nenhuma categoria sensível aparece em séries diárias de célula/bairro.
- [ ] Os limiares de 5 e 10 são aplicados na geração, na UI e em CSV.
- [ ] Testes de privacidade do pipeline/cliente passam (quando existirem).
- [ ] A interface não depende de ocultar dados que já estão públicos.
- [ ] Textos e legendas seguem linguagem neutra e incluem os avisos obrigatórios.
- [ ] Decisões ou exceções foram registradas na metodologia/changelog.

## Sinais de bloqueio

Interrompa e avise o desenvolvedor se encontrar:

- coordenada exata ou endereço em `public/`;
- categoria sensível em célula/bairro diário;
- célula/bairro com menos de 5 registros visível ou exportável;
- total sensível menor que 10 visível;
- alegação de que a supressão na UI protege os dados;
- texto que trate registros como risco real ou estigmatize bairros/pessoas;
- preenchimento de datas sem dados com zero.
