# Decisão: domínio oficial do projeto

- **Status:** aceita
- **Data:** 2026-12-18
- **Domínio:** `datacrime.com.br`
- **Registro:** já registrado pelo desenvolvedor no Registro.br
- **Aplicação:** Fase 5 — issue #46 (publicação e validação do site público)

## Decisão

O site será publicado no **GitHub Pages** usando o domínio próprio:

- **URL canônica:** `https://datacrime.com.br` (apex)
- **`www.datacrime.com.br`:** redireciona para o apex
- **HTTPS:** certificado gerenciado pelo GitHub Pages (opção “Enforce HTTPS” ativada)
- **Infraestrutura:** continua estática, sem backend, Cloudflare ou AWS

O domínio não altera a arquitetura de dados: os JSONs e recursos continuam estáticos no GitHub Pages e devem ser referenciados por caminhos relativos sempre que possível, evitando acoplamento à URL padrão `datacrime-brasil.github.io/datacrime`.

## Configuração de DNS (Registro.br)

No painel de DNS do domínio no Registro.br:

| Tipo | Nome | Valor |
|---|---|---|
| `A` | `@` (apex) | `185.199.108.153` |
| `A` | `@` (apex) | `185.199.109.153` |
| `A` | `@` (apex) | `185.199.110.153` |
| `A` | `@` (apex) | `185.199.111.153` |
| `CNAME` | `www` | `datacrime-brasil.github.io` |

- Registros `AAAA` do GitHub Pages são opcionais.
- Não usar `CNAME` no apex; o apex usa registros `A`.
- Opcionalmente, avaliar DNSSEC no Registro.br.
- A alteração de DNS é feita pelo desenvolvedor fora da jail; o agente não tem acesso ao painel do Registro.br.

## Configuração no repositório e no GitHub Pages

Na Fase 5 (#46), após o site estar sendo publicado pelo workflow de GitHub Pages:

1. Em **Settings → Pages → Custom domain**, informar `datacrime.com.br` e aguardar a verificação do DNS.
2. Ativar **Enforce HTTPS**.
3. Garantir que o artefato publicado contenha um arquivo `CNAME` com `datacrime.com.br` (por exemplo, `public/CNAME`), além da configuração no GitHub Pages.
4. Atualizar metadados de URL quando existirem: `canonical`, Open Graph, sitemap e links absolutos.
5. Documentar a URL final em `README`/metodologia e na issue #46.

## Validação no lançamento

- `https://datacrime.com.br` responde com HTTPS válido e carrega o site.
- `https://www.datacrime.com.br` redireciona para o apex.
- JSONs, mapas, filtros e páginas funcionam pelo domínio próprio.
- Smoke test pós-publicação registrado na issue #46.

## Fora de escopo desta decisão

- Alterar DNS no Registro.br.
- Alterar configurações de GitHub Pages antes do deploy inicial.
- Criar URLs absolutas com o domínio em código ainda não existente.
