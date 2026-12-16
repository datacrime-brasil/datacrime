# Matriz de publicação e privacidade

Referência para a skill `privacy-guard`. Em caso de dúvida, não publicar e escalar para o desenvolvedor.

| Conteúdo | Pode ir para JSON público? | Onde pode aparecer |
|---|---|---|
| Totais municipais diários de todas as categorias | Sim | `totaisMunicipio` / `AAAA.json` |
| Células H3 e bairros diários de categorias não sensíveis | Sim, agregados | `celulas` / `bairros` |
| Categorias sensíveis em totais municipais diários | Sim | `totaisMunicipio` |
| Categorias sensíveis em recortes amplos pré-agregados | Sim, com supressão | `recortesAmplos` |
| Categorias sensíveis por célula/bairro/dia | **Não** | — |
| Coordenadas exatas, endereços e logradouros | **Não** | — |
| Registros individuais / base bruta / boletins | **Não** | — |
| Células/bairros com menos de 5 registros na UI/CSV | **Não** | — |
| Totais sensíveis com menos de 10 registros na UI/CSV | **Não** | — |

## Limiares

- Célula ou bairro: mínimo **5** registros para exibição/exportação.
- Categoria sensível: mínimo **10** registros para exibição/exportação.
- Esses limiares não substituem as regras de publicação acima.

## Datas

- Filtro baseado na data do fato, não na data de registro do boletim.
- Datas inicial e final inclusivas.
- Fuso horário de referência: `America/Sao_Paulo`.
- Períodos sem cobertura não devem ser preenchidos com zero.
