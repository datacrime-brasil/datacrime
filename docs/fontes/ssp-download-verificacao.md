# Download e verificação dos XLSX da SSP-SP

- **Política:** os XLSX brutos da SSP-SP **não são redistribuídos** pelo
  projeto: não entram no Git, não usam Git LFS e não são anexados a GitHub
  Releases, assets ou issues. Ver `docs/fontes/ssp-termos-privacidade.md` para a
  ausência de licença explícita de redistribuição.
- **Registro no repositório:** apenas metadados e hashes em
  `data/estado.json`.
- **Referências:** metodologia (#33) e runbook (#44) devem referenciar este
  procedimento e a política de não redistribuição.

## 1. URL e metadados esperados (extração de 2026-12-16)

Padrão de URL:

```text
https://www.ssp.sp.gov.br/assets/estatistica/transparencia/spDados/SPDadosCriminais_{ANO}.xlsx
```

| Ano | Tamanho (bytes) | `ETag` | `Last-Modified` (GMT) | SHA-256 |
|---:|---:|---|---|---|
| 2022 | 199282273 | `"1dd089460b65e61"` | Tue, 30 Jun 2026 13:29:04 GMT | `608399e58e40da0d8dbb30d73db62add1408b4f354191c12f629b108b8f7e810` |
| 2023 | 218413769 | `"1dd088edc44a3c9"` | Tue, 30 Jun 2026 12:48:58 GMT | `84c595a451251b3c532f4483a672134813e5ec3e224ca27db58ec4854ee801df` |
| 2024 | 197574881 | `"1dd088f201fb5e1"` | Tue, 30 Jun 2026 12:51:30 GMT | `b58715efaf1128c971fc5113b5a856cbb29e3e09ece8706e2eec1827fbf10d26` |
| 2025 | 195899014 | `"1dd088f712a2186"` | Tue, 30 Jun 2026 12:53:42 GMT | `4ab5b40229d245a0f50b65e74ea9e9b7750bbdb3bff7b02d961d78b9c4143d8c` |
| 2026 | 156001199 | `"1dd7dd3618c1daf"` | Thu, 26 Nov 2026 18:24:44 GMT | `2277a07fa5cbb5051e6b4c1314b547ec31eef0dd1a5b4fb1d324c89e18f44f11` |

A extração de 2026 está parcial (dados de ocorrência até 2026-10-31), conforme
`docs/auditoria/fase-0-datas.md`.

## 2. Verificar os metadados sem baixar

Use `HEAD` na URL do ano e compare `ETag`, `Last-Modified` e
`Content-Length` com `data/estado.json`. O downloader do projeto faz isso
automaticamente:

```bash
uv run datacrime download --backfill
```

- Ano inalterado: `status=unchanged`, sem download.
- Ano corrente alterado: baixa e atualiza apenas aquele ano.
- Ano histórico (`< ano corrente`) alterado: não sobrescreve; registra em
  `revisoesPendentes` e exige revisão manual (`--permitir-historico` somente
  após aprovação).

## 3. Baixar e conferir localmente (fora do repositório)

Os brutos ficam apenas em cache local ignorado pelo Git (`.cache/ssp/`) ou
fora do repositório. Para baixar e conferir manualmente:

```bash
# exemplo para 2022; repetir para cada ano desejado
mkdir -p .cache/ssp
curl -fL --retry 3 -o .cache/ssp/SPDadosCriminais_2022.xlsx \
  "https://www.ssp.sp.gov.br/assets/estatistica/transparencia/spDados/SPDadosCriminais_2022.xlsx"

sha256sum .cache/ssp/SPDadosCriminais_2022.xlsx
stat -c '%s' .cache/ssp/SPDadosCriminais_2022.xlsx
```

Compare o SHA-256 e o tamanho com a tabela acima e com `data/estado.json`.
Também é possível usar o próprio downloader em um diretório de cache local:

```bash
uv run datacrime download --anos 2022 --force --cache-dir .cache/ssp
```

Depois do download, o ETL pode ser executado localmente:

```bash
uv run datacrime etl --data-extracao 2026-12-16
```

## 4. Se o hash ou os metadados mudarem

- **Ano corrente:** mudança esperada (novas competências/revisões); o pipeline
  atualiza o JSON daquele ano após validações.
- **Ano histórico:** trate como anomalia crítica: não publique
  automaticamente, registre a revisão pendente, investigue a causa com a SSP e
  só use `--permitir-historico` após revisão manual aprovada.
- **Novo layout/abas/colunas:** falhe a validação de esquema (#14) e atualize
  o dicionário/ETL com revisão.

## 5. O que nunca fazer

- Commitar `.xlsx`/`.xls`, objetos Git LFS ou amostras de microdados.
- Anexar XLSX brutos a Releases, assets, issues ou PRs.
- Copiar coordenadas exatas, endereços ou registros individuais para docs,
  fixtures, issues ou arquivos públicos.
