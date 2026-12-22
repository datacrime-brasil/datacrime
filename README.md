# DataCrime — São Carlos

Pipeline de dados e site estático com microdados criminais georreferenciados
da SSP-SP para São Carlos.

O projeto publica apenas estatísticas agregadas e suprimidas; nenhum dado
individual, endereço, coordenada exata ou XLSX bruto é versionado ou
redistribuído. As regras de publicação estão em
[`docs/privacidade/regras-publicacao.md`](docs/privacidade/regras-publicacao.md)
e em [`data/politica-privacidade.json`](data/politica-privacidade.json).

## Estado do projeto

- **Fase 0 — Descoberta e auditoria:** concluída (#1–#7).
  Auditorias em [`docs/auditoria/`](docs/auditoria/), decisões em
  [`docs/decisoes/`](docs/decisoes/) e fontes em [`docs/fontes/`](docs/fontes/).
- **Fase 1 — Pipeline e ingestão:** em andamento (#8–#16). Já implementados:
  ambiente Python (#9), downloader com detecção de mudanças (#10) e ETL/JSONs
  públicos com validação de privacidade (#11). Validações de anomalias,
  workflow e operação entram nas issues seguintes.

## Ambiente Python

Requisitos: [uv](https://docs.astral.sh/uv/) e Python 3.14 (o `uv` instala a
versão indicada em `.python-version`).

```bash
# instalar/atualizar o ambiente e criar o lockfile
uv sync

# verificar dependências e arquivos de referência da Fase 0
uv run datacrime check-env

# versão do CLI
uv run datacrime --version
```

## Comandos do pipeline

```bash
# verificar anos novos/alterados (padrão: ano corrente)
uv run datacrime download

# backfill manual de 2022 até o ano corrente
uv run datacrime download --backfill

# anos específicos e opções de revisão
uv run datacrime download --anos 2022 2026
uv run datacrime download --force
uv run datacrime download --permitir-historico

# gerar public/data/AAAA.json e indice.json a partir dos XLSX em .cache/ssp
uv run datacrime etl --data-extracao 2026-12-16
```

O downloader grava apenas metadados/hashes em `data/estado.json`; os XLSX
brutos ficam em `.cache/ssp/` (ignorado pelo Git) e não são redistribuídos.
Procedimento de download e verificação direto na SSP-SP:
[`docs/fontes/ssp-download-verificacao.md`](docs/fontes/ssp-download-verificacao.md).
Alterações em anos históricos (`< ano corrente`) geram `revisoesPendentes` e
exigem revisão manual antes de sobrescrever os dados publicados.

O ETL filtra São Carlos pelo código IBGE, particiona os JSONs pelo **ano da
ocorrência**, aplica o dicionário de naturezas/tipos de local, normaliza
bairros, agrega coordenadas válidas em H3 resolução 9 e valida cada arquivo
público contra `data/politica-privacidade.json` antes de gravá-lo. O contrato
detalhado está em
[`docs/pipeline/contrato-dados.md`](docs/pipeline/contrato-dados.md) e as
validações/bloqueios em
[`docs/pipeline/validacoes.md`](docs/pipeline/validacoes.md).

Antes de gravar, o pipeline valida esquema, variações bruscas de volume,
coordenadas inválidas, avanço da data máxima e alterações em anos históricos.
Anomalias críticas bloqueiam a publicação (`código de saída 3`) e, com
`--reportar-issue` e `GH_TOKEN`/`GITHUB_TOKEN`, abrem uma issue com resumo
agregado (sem microdados).

Dependências principais: Polars com leitura XLSX via `fastexcel` (Calamine),
H3, Shapely. Ferramentas de desenvolvimento: pytest e Ruff.

## Testes e lint

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

O teste mínimo (`tests/test_environment.py`) verifica a importação das
bibliotecas, a criação de célula H3 resolução 9, a presença dos arquivos de
referência e a execução do CLI.

## Estrutura do repositório

```text
.
├── pyproject.toml            # projeto, dependências, scripts e config de pytest/Ruff
├── uv.lock                   # lockfile reproduzível
├── .python-version           # versão do Python (3.14)
├── src/datacrime/
│   ├── __init__.py           # versão do pacote
│   ├── __main__.py           # execução com `python -m datacrime`
│   ├── cli.py                # CLI (check-env, download, etl)
│   ├── config.py             # caminhos e constantes da Fase 0
│   ├── downloader.py         # HEAD/ETag, retry, SHA-256 e data/estado.json
│   ├── etl.py                # normalização, classificação, H3 e leitura XLSX
│   ├── geo.py                # malha de São Carlos e validação de coordenadas
│   ├── reference.py          # dicionários e política de privacidade
│   ├── export_json.py        # cubos, supressão, AAAA.json e indice.json
│   ├── privacy.py            # validação fail-closed dos arquivos públicos
│   ├── validations.py        # esquema, anomalias e relatório de bloqueio
│   └── notifications.py      # issue idempotente de anomalia crítica
├── tests/
│   ├── conftest.py           # fixtures compartilhadas
│   ├── fixtures/             # CSVs sintéticos pequenos (sem dados reais)
│   ├── test_environment.py   # teste mínimo de instalação/execução
│   ├── test_downloader.py    # testes com HTTP simulado
│   ├── test_etl.py           # normalização, datas, bairros e coordenadas
│   ├── test_export_json.py   # agregação e CLI ETL
│   ├── test_privacy.py       # critérios T-PRIV-01..11
│   ├── test_validations.py   # esquema, anomalias e issue simulada
│   └── test_repository.py    # nenhum XLSX/LFS versionado
├── data/                     # dicionários, bairros, política, malha e estado
├── docs/                     # auditorias, decisões, fontes, privacidade e pipeline
└── .cache/                   # (ignorado) cache local de XLSX brutos
```

### Diretórios e arquivos previstos nas próximas issues

- `.cache/ssp/` — XLSX brutos baixados localmente (ignorado pelo Git; nunca
  redistribuído; ver #15).
- `data/estado.json` — metadados de download e hashes (sem dados brutos; #10).
- `public/data/AAAA.json`, `public/data/indice.json` — cubos públicos anuais e
  metadados (#11/#12).
- `public/data/heartbeat.json` — última execução bem-sucedida do workflow (#43).

## Front-end (Fase 2 — MVP)

O site estático fica em [`web/`](web/README.md) (Vite + React + TypeScript +
Tailwind + React Aria + Radix + MapLibre GL JS + H3). Comandos:

```bash
cd web
npm ci
npm run dev
npm test
npm run lint
npm run build   # gera web/dist/ com cópia de public/
```

O front-end consome apenas `public/data/indice.json` e `public/data/AAAA.json`
gerados pelo ETL; sem esses arquivos ele mostra estado de erro orientado a
dados. A agregação ocorre no cliente por período, com cache por ano e filtros
defensivos de privacidade (limiares 4/10 e sem reconstrução de suprimidos).
Detalhes em [`web/README.md`](web/README.md).

## Automação (GitHub Actions)

O workflow `.github/workflows/pipeline.yml` roda em:

- `schedule`: segunda-feira 12:17 UTC (09:17 de Brasília);
- `workflow_dispatch`: com opções `backfill` (baixa todos os anos com
  `--force` e reprocessa) e `data_extracao`;
- `push` na `main`: lint, testes, build estático (quando houver `package.json`)
  e deploy no GitHub Pages (quando existir `public/index.html`).

Permissões: `contents: write`, `pages: write`, `id-token: write` e
`issues: write` (apenas para abertura de issue de anomalia). Em execuções
agendadas/manuais, o workflow baixa apenas anos novos/alterados, executa
ETL/validações, grava `public/data/heartbeat.json`, commita dados/metadados
com o bot e publica o Pages no mesmo job. Anomalias críticas ou alteração de
ano histórico falham o job e abrem issue com resumo agregado; a publicação é
bloqueada. O deploy só é executado quando o site estático existe (`public/index.html`).

## Próximos passos

Validar o workflow em execução real após o push (#13/#16) e configurar o
GitHub Pages/domínio (#26/#46). Depois, Fase 3 (#27–#33: ranking de bairros
expandido, comparações, taxas do IBGE, CSV e metodologia) e Fase 4/5
(qualidade, testes E2E, acessibilidade, operação e lançamento).
