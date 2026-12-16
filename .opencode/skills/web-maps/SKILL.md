---
name: web-maps
description: Use ao implementar ou revisar mapas de calor, hexágonos H3, coroplético de bairros, filtros de período, agregação no cliente e estado na URL do site.
---

# Web Maps

Convenções para o front-end e as visualizações geográficas do site de ocorrências de São Carlos. As regras do `AGENTS.md` continuam obrigatórias; não faça push nem mutações remotas.

## Stack

- Vite + React + TypeScript + Tailwind CSS + Radix.
- MapLibre GL JS para mapas.
- React Aria DateRangePicker para o filtro de período.
- Recharts ou SVG próprio para gráficos.
- Agregação no cliente em TypeScript puro (dados são pequenos; sem Web Worker/DuckDB no MVP).

## Fluxo de consulta

1. Usuário escolhe período, por exemplo `12/12/2025` a `12/12/2026`.
2. Ler `indice.json` e identificar os anos necessários (ex.: 2025 e 2026).
3. Baixar apenas os JSONs desses anos, sob demanda, com cache.
4. Filtrar as datas inicial e final de forma **inclusiva** e somar séries em memória.
5. Recalcular mapas, totais, rankings e gráficos.

Regras:

- Usar data do fato; fuso `America/Sao_Paulo`.
- Nunca preencher datas fora da cobertura com zero.
- Bloquear ou ajustar datas fora da cobertura com aviso.
- Sempre exibir período selecionado, data da última extração, último dia disponível e aviso de que meses recentes podem ser preliminares.
- Sincronizar período, categoria, camada e filtros com a URL (estado compartilhável).
- Adaptar a granularidade do gráfico: dia para períodos curtos, semana para médios, mês para longos.

## Mapas

- Configurar MapLibre com mapa-base gratuito, atribuição visível e sem chave obrigatória; é a única dependência externa em runtime.
- **Mapa de calor:** densidade de registros por categoria/tipo de local; legenda “registros por área”, nunca “risco”; refletir filtros e período.
- **Hexágonos H3:** grade resolução 9 (~174 m de aresta); contagem por célula; detalhe ao clicar/tocar com total, participação por categoria e comparação com o total municipal.
- **Bairros:** coroplético e ranking por quantidade de registros; aplicar mínimo de 5; se não houver polígonos confiáveis, usar ranking/tabela com aviso de limites aproximados; linguagem neutra (“mais registros”).
- Não exibir células/bairros com menos de 5 registros nem categorias sensíveis com menos de 10.
- Toda visualização deve ter equivalente em tabela e navegação por teclado.
- Carregar camadas e anos somente sob demanda.

## Privacidade e baixa contagem

- A proteção efetiva está nos arquivos públicos; a UI não pode ser a única barreira.
- Aplicar os limiares em mapas, detalhes, rankings e tabelas.
- Quando o recorte tiver poucos registros, exibir mensagem explicativa em vez de mapa vazio, por exemplo:
  > “Poucos registros neste período para exibir o mapa com proteção de privacidade. Amplie o período ou veja o total da cidade.”
- Consultar a skill `privacy-guard` antes de alterar qualquer exibição/exportação de dados.

## Layout

- **Desktop:** mapa em tela cheia; filtros e camadas em painel lateral; detalhes de célula/bairro em painel à direita.
- **Mobile:** mapa no topo; chips essenciais de categoria/período/camada; filtros avançados em bottom sheet; navegação inferior (Mapa, Bairros, Dados, Sobre).
- Garantir alvos de toque de pelo menos 44 px, foco visível e estados de carregamento/erro/vazio.
- Testar em viewport de 360 px e em desktop.

## Qualidade

- Aplicar a skill `web-quality` antes de encerrar entregas de UI.
- Não publicar previsão de crimes, score de risco por endereço, rotas “seguras” ou linguagem estigmatizante.
