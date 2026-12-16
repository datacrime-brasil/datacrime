# AGENTS.md — Regras para agentes de IA

Este repositório pertence à organização `datacrime-brasil` e está hospedado em
`https://github.com/datacrime-brasil/datacrime`.

O GitHub Project associado ao repositório é o **#1 — "DataCrime Platform"**
(`https://github.com/orgs/datacrime-brasil/projects/1`). O antigo Project #5
("Crimes Sanca - Backlog"), pertencente à conta `viniciussm07`, não está mais
vinculado ao repositório. Estas regras valem também para qualquer outro Project
que venha a ser usado neste projeto.

## Regra principal: somente leitura por padrão

Todo agente que atuar neste repositório deve tratar o **repositório remoto** e
os **GitHub Projects** como **somente leitura**, salvo autorização explícita,
específica e dada pelo desenvolvedor (`viniciussm07`) na conversa.

## Limitações da ai-jail

Este ambiente roda dentro de uma ai-jail (bubblewrap + Landlock + seccomp).
Limitações verificadas:

- **Não tente fazer `git push`, `git fetch`, `git pull` ou `git ls-remote` no
  remote `origin`.** O remote usa SSH e a jail não tem `~/.ssh`, chaves ou
  agente SSH.
- O OpenSSH falha dentro da jail com:
  `Bad owner or permissions on /etc/ssh/ssh_config.d/20-systemd-ssh-proxy.conf`.
- O `~/.gitconfig` é montado como **somente leitura** e contém
  `url.git@github.com:.insteadof https://github.com/`, o que redireciona URLs
  HTTPS para SSH.
- Não é possível rodar `gh auth setup-git` para configurar credenciais Git.
- Não existe `~/.config/gh` na jail; o `gh` funciona com a variável de ambiente
  `GH_TOKEN`.
- A rede HTTPS de saída está liberada (`api.github.com` responde), então
  `gh api` e consultas GraphQL funcionam para leitura.
- A home vista pelo agente é privada/efêmera; configurações globais e chaves do
  host não estão disponíveis.

### Consequências práticas

- **Push via comandos Git não é um caminho disponível.** Não perca tempo
  tentando fazer o push funcionar.
- **É proibido contornar as limitações da jail** para acessar o remoto via Git,
  por exemplo:
  - sobrescrever `url.*.insteadOf`, `GIT_CONFIG_GLOBAL` ou `GIT_CONFIG_SYSTEM`;
  - usar `credential.helper`, `GIT_ASKPASS` ou tokens em URLs HTTPS;
  - trocar o remote para HTTPS manualmente;
  - copiar chaves SSH para dentro da jail.
- Quando uma alteração de código precisar ir para o remoto, o agente deve:
  1. fazer os commits localmente, na branch apropriada;
  2. informar claramente ao desenvolvedor qual branch/commit está pronto;
  3. entregar os comandos de push para que o desenvolvedor execute **fora da
     jail**.
- O bom funcionamento de `gh api`/GraphQL **não** é autorização para escrever.
  Toda mutação via API continua sujeita à regra de autorização explícita.
- Não usar a API de Contents do GitHub para tentar contornar a ausência de push.

## Proibido sem autorização explícita do desenvolvedor

### Repositório remoto (`origin`)

- Fazer `git push` de qualquer branch ou tag, incluindo force push e exclusão
  de branches/tags remotas.
- Criar, editar, fechar, reabrir, comentar ou fazer merge de issues, pull
  requests ou reviews.
- Criar, editar ou apagar releases, tags, assets, milestones ou labels.
- Disparar, reexecutar ou cancelar workflows (`workflow_dispatch` etc.).
- Alterar workflows, secrets, variáveis, GitHub Pages, colaboradores ou
  configurações do repositório.
- Editar arquivos ou qualquer conteúdo remoto pela API ou interface web do
  GitHub.

### GitHub Projects

- Adicionar, editar, mover, arquivar ou excluir itens.
- Alterar campos (Status, Priority, Size, Estimate, datas etc.), criar, editar
  ou apagar campos e views.
- Criar, editar, fechar ou apagar Projects.
- Qualquer mutação via `gh project ...` ou GraphQL, como
  `addProjectV2ItemById`, `updateProjectV2ItemFieldValue`, `createProjectV2`
  e equivalentes.

## Permitido sem autorização adicional (somente leitura)

- Comandos Git locais: `git status`, `git log`, `git diff`, `git show`,
  `git branch -a`, `git add`, `git commit`, `git switch` e criação de branches
  locais, desde que façam parte da tarefa solicitada.
- `gh auth status`, `gh repo view` e `gh api` com métodos HTTP de leitura
  (`GET`).
- Consultas GraphQL do tipo `query`.
- Ler issues, pull requests, releases, workflows, conteúdo do repositório e
  Projects (itens, campos e views).

## Autorização

- A autorização deve ser explícita e específica: por exemplo, "crie uma issue
  com este texto" ou "adicione este item ao Project #1 e marque Status = Todo".
- Um pedido genérico como "implemente essa feature" autoriza apenas alterações
  locais; não autoriza escrita via API, criação de PR/issue nem edição de
  Project.
- A autorização vale para a ação descrita naquela execução; não é permanente
  nem se estende automaticamente a ações futuras.
- Antes de qualquer operação de escrita via API, confirme o alvo (repositório,
  issue, PR ou Project) e, em caso de dúvida, pergunte.
- Como o push Git não funciona na jail, uma autorização para "publicar" código
  significa preparar o commit local e entregar as instruções de push ao
  desenvolvedor, não tentar contornar a jail.
- Se uma ação autorizada puder disparar automações (por exemplo, uma alteração
  que inicia um deploy), avise o desenvolvedor antes.

## Credenciais

- O acesso ao GitHub pode estar disponível via variável de ambiente `GH_TOKEN`.
- Nunca exibir, imprimir, logar, copiar, commitar ou compartilhar tokens,
  senhas ou conteúdo de arquivos de credenciais.
- Nunca pedir ao usuário para colar token no chat.
- Nunca gravar tokens em arquivos do repositório.

## Escopo

Estas regras valem para todos os agentes de IA que trabalharem neste
repositório, independentemente do modo ou da ferramenta.

Alterações neste próprio `AGENTS.md` só podem ser feitas com pedido explícito
do desenvolvedor.
