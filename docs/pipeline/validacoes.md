# Validações de esquema e anomalias do pipeline (#14)

As regras abaixo evitam falhas silenciosas quando a SSP-SP muda o layout,
revisa arquivos ou para de publicar dados. Toda anomalia crítica **bloqueia a
publicação** e gera resumo agregado (sem microdados, coordenadas exatas,
endereços ou boletins).

## 1. Validação de esquema (antes de processar)

Implementada em `src/datacrime/validations.py` e executada por `run_etl`:

- colunas obrigatórias presentes e sem ambiguidade de aliases (`esquema_colunas`
  — crítica);
- colunas desconhecidas geram aviso (`colunas_desconhecidas`) para revisão;
- `DATA_OCORRENCIA_BO`: deve haver ao menos uma data parseável quando há
  valores não vazios (`esquema_tipo_data` — crítica);
- `LATITUDE`/`LONGITUDE`: deve haver ao menos um valor numérico quando há
  valores não vazios (`esquema_tipo_coordenada` — crítica);
- colunas obrigatórias `codigo_ibge`, `municipio_circunscricao` e
  `natureza_apurada` não podem estar totalmente vazias
  (`valores_obrigatorios_ausentes` — crítica).

## 2. Anomalias de conteúdo

`detect_anomalies` compara o resultado atual com o baseline (normalmente o
`public/data/indice.json` anterior) e com o estado de download:

| Regra | Código | Severidade | Limite padrão |
|---|---|---|---|
| Variação brusca de registros de São Carlos por arquivo | `variacao_brusca_registros` | crítica | > 30% vs. baseline do mesmo ano |
| Aumento anormal da taxa de coordenadas inválidas | `aumento_coordenadas_invalidas` | crítica | > 10 p.p. vs. baseline |
| Última data coberta não avançou | `sem_avanco_data_maxima` | crítica | ≥ 7 dias desde a extração anterior |
| Arquivo de ano histórico alterado | `ano_historico_alterado` | crítica | qualquer `revisoesPendentes` do downloader |
| Defasagem da última data sem baseline | `defasagem_data_maxima` | aviso | > 90 dias desde a extração |

Os limites são configuráveis nos parâmetros de `detect_anomalies`.

## 3. Regra de bloqueio para ano histórico alterado

1. O downloader compara `ETag` e `Last-Modified` do ano com
   `data/estado.json`.
2. Se um ano **histórico** (`< ano corrente`) mudou, o downloader **não
   sobrescreve** o arquivo/estado: registra a entrada em
   `revisoesPendentes` e retorna `manual_review`.
3. O ETL/validação lê `revisoesPendentes` e emite `ano_historico_alterado`
   (crítica), **bloqueando a gravação** de `public/data/AAAA.json` e
   `indice.json`.
4. A issue de anomalia é aberta com resumo agregado (sem microdados).
5. Só após revisão manual o desenvolvedor pode reexecutar com
   `--permitir-historico`.

Ano corrente com mudança normal de dados continua permitido, desde que as
demais validações passem.

## 4. Notificação automática de anomalias

- Implementada em `src/datacrime/notifications.py`.
- Usa a API REST do GitHub com `GH_TOKEN`/`GITHUB_TOKEN` e a permissão
  `issues: write` prevista no workflow da #13.
- Título/corpo levam o marcador `[ANOMALIA-DADOS]`; antes de criar, procura
  issue aberta com o marcador para evitar duplicatas.
- O corpo contém apenas códigos, mensagens e métricas agregadas das anomalias
  críticas.
- No CLI, `uv run datacrime etl --reportar-issue` aciona a abertura quando há
  anomalia crítica; sem o token, apenas registra o aviso e continua sem
  publicar.

## 5. Testes

- `tests/test_validations.py`: esquema (colunas, datas, coordenadas, valores
  obrigatórios), variação de registros, coordenadas inválidas, ausência de
  avanço de data, ano histórico, abertura simulada/idempotente de issue e
  bloqueio do CLI sem gerar JSON público.
