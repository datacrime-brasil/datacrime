"""Caminhos e constantes compartilhados pelo pipeline.

Os caminhos são relativos à raiz do repositório para que a execução local,
testes e GitHub Actions usem a mesma estrutura.
"""

from __future__ import annotations

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]

# Dados versionados de referência (Fase 0).
DATA_DIR = ROOT_DIR / "data"
DICIONARIO_PATH = DATA_DIR / "dicionario.json"
BAIRROS_PATH = DATA_DIR / "bairros.json"
POLITICA_PRIVACIDADE_PATH = DATA_DIR / "politica-privacidade.json"
MALHA_SAO_CARLOS_PATH = DATA_DIR / "malha-sao-carlos.geojson"
ESTADO_PATH = DATA_DIR / "estado.json"

# Saídas públicas consumidas pelo site estático.
PUBLIC_DIR = ROOT_DIR / "public"
PUBLIC_DATA_DIR = PUBLIC_DIR / "data"
INDICE_PATH = PUBLIC_DATA_DIR / "indice.json"
HEARTBEAT_PATH = PUBLIC_DATA_DIR / "heartbeat.json"

# Área local de trabalho para arquivos baixados da SSP-SP.
# Os XLSX brutos não são versionados nem redistribuídos.
RAW_DATA_DIR = ROOT_DIR / ".cache" / "ssp"

# Constantes da fonte e das regras da Fase 0.
SSP_XLSX_URL_TEMPLATE = (
    "https://www.ssp.sp.gov.br/assets/estatistica/transparencia/spDados/SPDadosCriminais_{ano}.xlsx"
)
MUNICIPIO_IBGE = "3548906"
MUNICIPIO_NOME = "São Carlos"
PRIMEIRO_ANO = 2022
DATA_INICIAL_PUBLICA = "2022-01-01"
H3_RESOLUTION = 9
TIMEZONE = "America/Sao_Paulo"
