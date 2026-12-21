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
- **Fase 1 — Pipeline e ingestão:** em andamento (#8–#16). A #9 configura o
  ambiente e a estrutura inicial; downloader, ETL, agregações, validações e
  workflow entram nas issues seguintes.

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
│   ├── cli.py                # CLI inicial (`--version`, `check-env`)
│   └── config.py             # caminhos e constantes da Fase 0
├── tests/
│   └── test_environment.py   # teste mínimo de instalação/execução
├── data/                     # dicionários, bairros e política de privacidade
├── docs/                     # auditorias, decisões, fontes e privacidade
└── .cache/                   # (ignorado) cache local de XLSX brutos
```

### Diretórios e arquivos previstos nas próximas issues

- `.cache/ssp/` — XLSX brutos baixados localmente (ignorado pelo Git; nunca
  redistribuído; ver #15).
- `data/estado.json` — metadados de download e hashes (sem dados brutos; #10).
- `public/data/AAAA.json`, `public/data/indice.json` — cubos públicos anuais e
  metadados (#11/#12).
- `public/data/heartbeat.json` — última execução bem-sucedida do workflow (#43).

## Comandos planejados

Os subcomandos de download, ETL e validação serão adicionados nas issues
#10–#14. Até lá, o CLI expõe apenas `--version` e `check-env`.
