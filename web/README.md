# Front-end DataCrime — São Carlos

MVP estático em Vite + React + TypeScript + Tailwind CSS, com React Aria
Components, Radix Dialog, MapLibre GL JS, H3 (`h3-js`) e gráficos SVG próprios.

## Comandos

```bash
cd web
npm ci
npm run dev          # desenvolvimento
npm run build        # tsc --noEmit + build Vite em dist/
npm run preview      # prévia do build
npm run lint         # ESLint
npm run format:check # Prettier
npm test             # Vitest
```

O build usa `base: './'` (caminhos relativos, compatível com GitHub Pages e
com o domínio `datacrime.com.br`) e copia `../public` (JSONs anuais,
`indice.json` e `heartbeat.json`) para `dist/data/`. O workflow da raiz
(`.github/workflows/pipeline.yml`) é o único responsável pelo deploy no Pages.

## Estrutura

```text
web/
├── index.html
├── package.json / package-lock.json
├── vite.config.ts          # Vite, Tailwind, Vitest/jsdom, publicDir ../public
├── eslint.config.js
├── tsconfig.json
└── src/
    ├── App.tsx             # estado da URL, carregamento por período e abas
    ├── main.tsx
    ├── index.css
    ├── components/
    │   ├── PeriodSelector.tsx  # React Aria DateRangePicker + atalhos
    │   ├── Filters.tsx         # categoria, tipo de local e camada
    │   ├── MapView.tsx         # MapLibre: hexágonos H3 e mapa de calor
    │   ├── Charts.tsx          # distribuição e série temporal + tabelas
    │   ├── Tables.tsx          # tabelas equivalentes de células/bairros
    │   └── DetailPanel.tsx     # detalhe da célula H3
    └── data/
        ├── types.ts
        ├── dates.ts            # diaDoAno, datas inclusivas, semanas/meses
        ├── aggregation.ts      # agregação no cliente e filtros defensivos
        ├── loader.ts           # fetch sob demanda com cache por ano
        ├── urlState.ts         # URL compartilhável e atalhos de período
        └── *.test.ts           # testes Vitest
```

## Privacidade e UX

- Consome apenas `public/data/indice.json` e `AAAA.json` já suprimidos:
  célula/bairro >= 4; categoria sensível >= 10 e só em totais municipais/mensais.
- Não infere contagens omitidas (sem subtração/combinação de recortes).
- Categoria sensível selecionada oculta mapa e bairros, mantendo totais
  municipais.
- Dias sem dados não são preenchidos com zero.
- Mapa e gráficos têm tabelas equivalentes; navegação por teclado, foco
  visível, alvos de toque >= 44 px e textos neutros (“registros por área”,
  nunca “risco”).
- Mobile: mapa no topo, filtros em bottom sheet (Radix Dialog) e navegação
  inferior (Mapa, Bairros, Dados, Sobre).
