# Flood Fusion SP

Pipeline de dados que cruza notícias com registros oficiais de alagamentos para identificar vias intransitáveis durante chuvas severas em São Paulo.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Status](https://img.shields.io/badge/escopo-prova%20de%20conceito-lightgrey)

<p align="center">
  <img src="docs/img/painel-web.png" alt="Painel web local do Flood Fusion SP com indicadores, mapa e fontes de dados" width="900">
</p>

<p align="center"><sub>Painel local executado com os dados de amostra do repositório.</sub></p>

## Problema

Informações sobre alagamentos estão dispersas entre textos jornalísticos não estruturados e boletins tabulares da Defesa Civil. O projeto as unifica em uma única base georreferenciada e com janela de tempo.

## Funcionalidades

- **Coleta:** notícias do G1 (RSS) e boletins do CGE/SAISP, com modelos validados por Pydantic.
- **Extração de entidades:** logradouros e pontos de referência nos textos, com spaCy e regras de endereço.
- **Normalização temporal:** expressões como "das 16h34 às 17h05" convertidas em intervalos ISO 8601.
- **Geocodificação:** vias localizadas na malha do OpenStreetMap com OSMnx e *fuzzy matching*.
- **Fusão espaço-temporal:** cruzamento por sobreposição de horário e buffer de 300 m em SIRGAS 2000 / UTM 23S, com saída em GeoJSON.
- **Painel web local:** mapa Leaflet e tabelas para consultar os resultados.

```mermaid
flowchart LR
    A[Notícias] --> B[NER] --> C[Normalização temporal] --> D[Geocodificação]
    E[CGE / SAISP] --> F[Padronização] --> G[Geocodificação]
    D --> H[Fusão espaço-temporal]
    G --> H
    H --> I[(GeoJSON final)]
```

**Escopo validado:** distrito de Itaquera (SP), eventos de 17 e 18/01/2024. É uma prova de conceito com amostra pequena; veja resultados e limitações em [docs/DETALHES_TECNICOS.md](docs/DETALHES_TECNICOS.md).

## Tecnologias

Python · Pydantic · Requests · BeautifulSoup · spaCy · pandas · GeoPandas · OSMnx · Shapely · pytest · JavaScript e Leaflet (painel)

## Como executar

Requer Python 3.10+. Em alguns sistemas, GDAL e GEOS precisam estar instalados.

```bash
git clone https://github.com/yanpefnsc/flood-fusion-sp.git
cd flood-fusion-sp
python -m venv .venv
source .venv/bin/activate        # Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m spacy download pt_core_news_sm
```

O repositório inclui dados de amostra, então o painel e os testes funcionam sem coleta ao vivo:

```bash
python web_server.py             # painel em http://127.0.0.1:8765
python main.py                   # pipeline completo
```

## Testes

```bash
python -m pytest
```

Cobrem os modelos de dados, a normalização temporal e o adaptador de dados do painel.

## Documentação

- [Detalhes técnicos](docs/DETALHES_TECNICOS.md): resultados, dicionário de dados, limitações e fontes.
- [Painel web](docs/PAINEL_WEB.md): telas e arquitetura do front-end.

## Autoria

Desenvolvido por [yanpefnsc](https://github.com/yanpefnsc) (coleta, geocodificação, fusão e orquestração), [Hyak00](https://github.com/Hyak00) (download CGE/SAISP e NER) e [SrPoggers](https://github.com/YoshiroD) (painel web e servidor local).
