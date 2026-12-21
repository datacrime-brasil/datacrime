---
name: release-ops
description: Use ao criar ou alterar workflows do GitHub Actions, deploy no GitHub Pages, cron semanal, backfill, heartbeat, aviso de defasagem, releases ou runbook de operação.
---

# Release Ops

Convenções de CI/CD e operação do site estático. As regras do `AGENTS.md` continuam obrigatórias; **disparar workflow, criar release, alterar secrets/Pages ou fazer push são escritas remotas e exigem autorização explícita do desenvolvedor**. Dentro da ai-jail, push via Git não funciona; prepare commits locais e entregue os comandos de push para o desenvolvedor executar fora da jail.

## Triggers do workflow

- `schedule`: semanal, por exemplo `17 12 * * 1` (segunda-feira, 09:17 de Brasília; minuto fora do topo da hora).
- `workflow_dispatch`: execução manual e backfill inicial.
- `push` na branch `main`: testes, build e deploy quando o código mudar.

## Etapas do job agendado

1. Percorrer os anos de 2022 até o ano atual.
2. Fazer `HEAD` em `SPDadosCriminais_{ANO}.xlsx` e comparar `ETag`/`Last-Modified` com `data/estado.json`.
3. Baixar apenas anos novos ou alterados.
4. Calcular SHA-256 e registrar URL, `ETag`, `Last-Modified`, data da extração e período coberto.
5. Não redistribuir o XLSX bruto; registrar apenas metadados e hashes em `data/estado.json` (ver seção de armazenamento).
6. Ler o XLSX com `calamine`, filtrar São Carlos, normalizar e gerar o JSON do ano.
7. Rodar testes e validações de anomalia (esquema, queda/aumento brusco, coordenadas inválidas, data máxima parada, alteração inesperada de ano histórico).
8. Atualizar `public/data/`, `estado.json`, `indice.json` e `heartbeat.json`.
9. Fazer commit com o bot do GitHub Actions.
10. Executar build estático e publicar com `actions/deploy-pages`.

## Permissões e publicação

- Permissões do workflow: `contents: write`, `pages: write`, `id-token: write`.
- Commits feitos com `GITHUB_TOKEN` não disparam novos workflows; commit, build e deploy devem acontecer no mesmo job.
- **Ano corrente sem anomalias:** publicar automaticamente após os testes.
- **Ano histórico alterado ou anomalia crítica:** falhar, abrir issue com resumo e exigir revisão manual antes de publicar.
- Não usar Cloudflare, AWS, API própria, banco de dados ou Git LFS.
- Arquivos acima de 100 MiB são rejeitados pelo Git comum; XLSX brutos não são commitados nem publicados em Releases (sem licença explícita de redistribuição; ver `docs/fontes/ssp-termos-privacidade.md`).
- GitHub Pages serve gzip automaticamente; não gerar `.json.gz` manualmente.

## Prevenção de falhas silenciosas

- Agendamentos do GitHub Actions podem atrasar ou ser descartados sob carga; usar minuto fora do topo da hora.
- Em repositório público, workflows agendados são desativados após 60 dias sem atividade; gravar `heartbeat.json` a cada execução bem-sucedida ajuda a manter atividade e diagnosticar.
- Se o último dia disponível ficar parado além do esperado, o site deve exibir aviso de defasagem e o workflow deve falhar/notificar.
- Registrar cada execução relevante e documentar como investigar falhas.

## Armazenamento dos XLSX brutos

- Postura padrão: **não redistribuir os XLSX brutos** (não há licença explícita localizada em `docs/fontes/ssp-termos-privacidade.md`). Manter no repositório apenas URL, `ETag`, `Last-Modified`, tamanho, SHA-256, data da extração e período coberto em `data/estado.json`.
- Documentar como baixar e conferir novamente os arquivos diretamente na SSP-SP.
- Qualquer armazenamento futuro de snapshot exige decisão explícita do desenvolvedor, base legal/licença e armazenamento privado fora do repositório público.
- Nunca commitar XLSX no repositório, nem usar Git LFS, nem anexar brutos a Releases/assets/issues.

## Runbook de operação

Documentar e manter atualizados:

- execução manual, backfill e reprocessamento de ano específico;
- resposta a mudança de layout/URL da SSP e a falhas de workflow;
- revisão de anos históricos e procedimento de rollback de dados publicados;
- primeiro ciclo real validado, tempos e problemas encontrados;
- canais oficiais e links úteis (190, 180 etc.), se houver página de ajuda.

## Checklist antes de alterar workflow

- [ ] Nenhuma escrita remota será executada sem autorização explícita.
- [ ] Permissões mínimas necessárias estão configuradas.
- [ ] Falhas e anomalias geram notificação/issue e não publicam dados suspeitos automaticamente.
- [ ] Backfill e execução manual continuam funcionando.
- [ ] Nenhuma dependência de Cloudflare, AWS, backend, banco ou LFS foi introduzida.
