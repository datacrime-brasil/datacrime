# Checklist de qualidade — web

## Acessibilidade (WCAG 2.2 AA)

- [ ] Navegação por teclado em todos os fluxos principais.
- [ ] Foco visível e ordem de foco lógica.
- [ ] Textos alternativos e nomes acessíveis em mapas, gráficos e botões.
- [ ] Alvos de toque ≥ 44 px.
- [ ] Paleta segura para daltonismo; cor não é o único código.
- [ ] Equivalente em tabela para cada visualização.
- [ ] Teste com leitor de tela nos fluxos principais.
- [ ] axe/Lighthouse sem violações críticas ou sérias nas páginas principais.

## Desempenho mobile

- [ ] LCP ≤ 2,5 s em celular intermediário/4G (medido e registrado).
- [ ] Apenas os JSONs dos anos necessários são baixados.
- [ ] Camadas e mapas carregados sob demanda.
- [ ] Mapa-base vetorial e assets otimizados.
- [ ] Lighthouse CI em viewport mobile.

## Testes

- [ ] Vitest: datas inclusivas, virada de ano, ano bissexto, agregação, granularidade adaptativa, limiares 5/10, comparação de períodos.
- [ ] Playwright: período, filtros, mapas, detalhes, tabelas, URL compartilhável, 360 px e desktop.
- [ ] pytest: normalização, JSONs anuais, privacidade e reconciliação.
- [ ] Suítes integradas ao CI.

## Conteúdo

- [ ] Linguagem neutra (“mais registros”, “registros por área”).
- [ ] Aviso de registros oficiais ≠ risco real.
- [ ] Cobertura, último dia disponível, data da extração e dados preliminares exibidos.
- [ ] Mensagem de baixo volume de registros exibida quando aplicável.

## Dados

- [ ] Totais da tela conferem com JSONs anuais e contagem de São Carlos no XLSX.
- [ ] Nenhum arquivo público contém coordenadas exatas, endereços, base bruta ou séries diárias sensíveis.
- [ ] CSV exportado confere com a tela e respeita privacidade/supressão.
