---
name: web-quality
description: Use antes de concluir qualquer entrega de UI ou durante a Fase 4 para validar acessibilidade WCAG 2.2 AA, desempenho mobile, testes, textos e reconciliação de dados.
---

# Web Quality

Checklist de qualidade para o site estático. As regras do `AGENTS.md` continuam obrigatórias. Consulte também `references/checklist.md`.

## Acessibilidade — WCAG 2.2 AA

- Navegação completa por teclado e foco visível.
- Textos alternativos e nomes acessíveis em controles, mapas, gráficos e ícones.
- Alvos de toque com pelo menos 44 px.
- Paleta segura para daltonismo; cor nunca é o único código de informação.
- Toda visualização tem equivalente em tabela.
- Fluxos principais validados com leitor de tela.
- Auditoria com axe/Lighthouse nas páginas principais; corrigir violações críticas e sérias.

## Desempenho

- Meta de LCP ≤ 2,5 s em celular intermediário/4G.
- Carregar apenas os JSONs dos anos necessários e camadas sob demanda.
- Avaliar tamanho dos arquivos anuais e compressão da entrega.
- Preferir mapa-base vetorial e assets otimizados.
- Medir com Lighthouse CI em viewport mobile e registrar resultados/limitações.

## Testes

- **Vitest:** filtro inclusivo de datas, virada de ano, ano bissexto, agregação por período, granularidade adaptativa, limiares de privacidade (5/10) e comparação de períodos.
- **Playwright:** fluxos de seleção de período, filtros, mapas, detalhes, tabelas, URL compartilhável, viewport de 360 px e desktop.
- **Pipeline (pytest):** normalização, geração dos JSONs, privacidade e reconciliação.
- Integrar as suítes ao CI.

## Conteúdo e linguagem

- Linguagem neutra: “mais registros”, “registros por área”; nunca “risco”, “mais perigoso” ou estigmatização de bairros/pessoas.
- Explicar que os dados são registros oficiais, não risco real.
- Exibir avisos de cobertura, defasagem, último dia disponível, data da extração e dados preliminares.
- Revisar microcopy, legendas e mensagens de privacidade; não expor contagens abaixo dos limiares.

## Reconciliação e privacidade

- Conferir totais exibidos com a soma dos JSONs anuais e com a contagem de São Carlos no XLSX.
- Verificar que arquivos públicos não contêm coordenadas exatas, endereços, base bruta ou séries diárias sensíveis.
- Verificar que CSV exportado confere com a tela e respeita as mesmas regras de privacidade.
- Consultar a skill `privacy-guard` para mudanças em dados/exibições.

## Definição de pronto

- [ ] Fluxo principal funciona em 360 px e desktop, por teclado e com leitor de tela.
- [ ] Sem violações críticas/sérias de acessibilidade nas páginas principais.
- [ ] Meta de desempenho avaliada e registrada.
- [ ] Testes unitários e E2E aplicáveis passando.
- [ ] Textos revisados com linguagem neutra e avisos obrigatórios.
- [ ] Privacidade e reconciliação verificadas.
