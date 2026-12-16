---
name: project-backlog
description: "Use somente ao consultar ou, com autorização explícita do desenvolvedor, criar/editar issues, sub-issues e cards no GitHub Project #1 da organização datacrime-brasil."
---

# Project Backlog

Fluxo para consultar e gerenciar o backlog no repositório `datacrime-brasil/datacrime` e no Project #1 da organização `datacrime-brasil`. As regras do `AGENTS.md` são obrigatórias: **o padrão é somente leitura**; qualquer mutação remota exige autorização explícita, específica e dada pelo desenvolvedor na conversa.

## Regras de autorização

- Não crie, edite, feche, comente ou apague issues, sub-issues, cards, campos ou views sem autorização explícita.
- Um pedido genérico como “implemente a feature” não autoriza escrita no Project nem criação de issue.
- A autorização vale para a ação descrita naquela execução; não é permanente.
- Não crie labels, milestones, campos ou views novos sem que isso esteja incluído na autorização.
- Nunca use mutações GraphQL para contornar a ausência de `git push` na ai-jail nem para publicar código.
- Nunca exiba ou registre o `GH_TOKEN`.

## Ambiente e acesso

- Organização: `datacrime-brasil`.
- Repositório: `datacrime-brasil/datacrime` (público, branch padrão `main`).
- Project vinculado ao repositório: **#1 — DataCrime Platform**, org-owned, privado e aberto, `https://github.com/orgs/datacrime-brasil/projects/1`.
- O antigo Project #5 ("Crimes Sanca - Backlog"), user-owned sob `viniciussm07`, não está mais vinculado ao repositório. Não o altere sem autorização explícita.
- Prefira `gh api graphql` para operações no Project; se usar `gh project`, confira antes o resultado/estado atual. O token vem de `GH_TOKEN`; verifique permissões com `gh auth status` sem exibir o token.
- IDs verificados e opções de campos estão em `references/project-1.md`. Consulte o estado atual antes de mutar, caso algo tenha mudado.

## Modelo de hierarquia

- Épicos (issues-pai) representam fases do plano.
- Sub-issues representam tarefas acionáveis vinculadas ao épico via `addSubIssue`.
- Cada issue (épico e sub-issue) também deve ser adicionada como card no Project para aparecer no board.
- Estrutura atual verificada: 6 épicos (#1, #8, #17, #27, #34, #41) e 41 sub-issues (#2–#7, #9–#16, #18–#26, #28–#33, #35–#40, #42–#47), todos no Project #1 em `Status = Backlog`.

## Operações de leitura permitidas sem autorização adicional

- `gh auth status`, `gh repo view`, `gh api` com `GET`.
- Consultas GraphQL `query` para listar issues, itens, campos, views e relações pai/filho.
- Exemplos de verificação:
  - listar issues abertas e seu `parent`/`subIssues`;
  - listar itens do Project e valores de `Status`;
  - confirmar se todas as issues esperadas estão no Project.

## Operações de escrita (somente com autorização explícita)

Usar GraphQL via `gh api graphql`, preferindo operações idempotentes e verificando duplicatas antes de criar.

1. **Criar issue:** `createIssue(input: {repositoryId, title, body})` → retorna `issue { id number url }`.
2. **Vincular sub-issue:** `addSubIssue(input: {issueId: <pai>, subIssueId: <filho>})` — ambos devem ser issues do mesmo repositório.
3. **Adicionar ao Project:** `addProjectV2ItemById(input: {projectId, contentId: <issueId>})` → retorna `item { id }`.
4. **Definir campo:** `updateProjectV2ItemFieldValue(input: {projectId, itemId, fieldId, value: {singleSelectOptionId: ...}})` — para `Status = Backlog`, usar o ID da opção.

Depois de qualquer mutação:

- Conferir `items.totalCount`, se todas as issues estão no Project e se o `Status` está correto.
- Conferir relações `parent`/`subIssues` e se cada sub-issue está no épico certo.
- Informar ao desenvolvedor o que foi criado/alterado e os números/URLs das issues.

## Dados do Project

Consulte `references/project-1.md` para IDs do repositório, Project, campos, opções e mapeamento inicial das fases.
