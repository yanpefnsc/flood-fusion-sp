# Detalhes técnicos

Informações de referência do Flood Fusion SP: resultados do recorte validado, dicionário de dados, painel web, limitações e fontes. Visão geral e instruções de execução: [README](../README.md).

## Resultado atual

Sobre esse recorte, o pipeline gerou **5 ocorrências** (geometrias `MultiLineString`, seguindo o traçado das vias no OpenStreetMap):

| `status_fusao` | Ocorrências | `confianca_geral` |
|---|---|---|
| `CONFIRMADO_DUPLO` | 1 | 1.0 |
| `APENAS_CGE` | 4 | 0.85 |
| `APENAS_MIDIA` | 0 | – |

| Via | Janela (horário de Brasília) | Status |
|---|---|---|
| Rua Cunha Porã | 17/01/2024, 16:18 – 17:05 | `CONFIRMADO_DUPLO` |
| R. Itagimirim | 17/01/2024, 16:23 – 17:15 | `APENAS_CGE` |
| Av. Itaquera | 17/01/2024, 16:25 – 16:56 | `APENAS_CGE` |
| Av. Miguel Ignácio Curi | 17/01/2024, 16:47 – 17:06 | `APENAS_CGE` |
| Av. Jacu-Pêssego / N. Trabalhadores | 17/01/2024, 17:33 – 17:37 | `APENAS_CGE` |

**Como ler esse resultado:** a única confirmação dupla liga uma menção da Rua Cunha Porã a um registro do CGE na Av. Itaquera, por proximidade (buffer de 300 m) e sobreposição de horário. Veja as ressalvas em [Limitações](#limitações).

## Dicionário de dados

Produto final: `data/processed/intransitabilidade_itaquera_final.geojson`.

| Campo | Tipo | Descrição | Exemplo |
|---|---|---|---|
| `logradouro` | `string` | Via identificada. Registros do CGE mantêm a grafia do boletim (abreviada, em maiúsculas). | `"Rua Cunha Porã"`, `"AV ITAQUERA"` |
| `inicio_evento` | `string` | Início da obstrução, em ISO 8601 com fuso explícito. | `"2024-01-17T19:18:00+00:00"` |
| `fim_evento` | `string` | Fim da obstrução, mesmo formato. | `"2024-01-17T20:05:00+00:00"` |
| `status_fusao` | `string` | Validação cruzada. | `CONFIRMADO_DUPLO`, `APENAS_CGE`, `APENAS_MIDIA` |
| `fontes` | `string` | Fontes que sustentam a ocorrência. | `"G1+CGE"`, `"CGE"`, `"G1"` |
| `confianca_geral` | `float` | Confiança atribuída à ocorrência, em `[0.0, 1.0]`. Ver regra abaixo. | `1.0`, `0.85` |
| `geometry` | `Geometry` | Geometria em WGS 84 (EPSG:4326); neste recorte, `MultiLineString`. | – |

**Regra da confiança (heurística fixa, não calibrada):** `1.0` para dupla confirmação; `0.85` para registros do CGE sem confirmação; para ocorrências só de mídia, vale a confiança da geocodificação (`1.0` se a via foi encontrada, menor se houve similaridade parcial ou fallback para o centroide).

## Visualizando o resultado

### Painel web integrado

Veja o [guia da entrega do front-end e integração de dados](PAINEL_WEB.md)
para conhecer as telas, a arquitetura, as limitações e o roteiro de revisão.

Na raiz do projeto, execute:

```powershell
python web_server.py
```

Abra **http://127.0.0.1:8765**. Para outra porta, use `python web_server.py --port 8766`.
O servidor utiliza somente a biblioteca padrão do Python e escuta apenas na máquina local.
Não é necessário instalar Node.js nem as dependências geoespaciais para consultar o painel.

O front em `frontend/` oferece:

- Visão geral com indicadores calculados sobre os filtros, mapa e linha do tempo.
- Busca por via ou referência, filtro de data e condição da via.
- Bases separadas para registros CGE e resultados da fusão, sem contagem duplicada.
- Detalhes de cada ocorrência, link ao boletim original e exportação CSV do recorte.
- Notícias e boletins com entidades, menções temporais e arquivos de origem.
- Inventário com download dos arquivos de dados e disponibilidade das etapas do pipeline.
- Interface responsiva, navegação por teclado e estados de erro ou ausência de dados.

Os CSVs e JSONLs são lidos diretamente de `data/`. O botão **Atualizar dados** relê
os arquivos sem reiniciar o servidor. Os registros transitáveis também são preservados.
Notícias repetidas em etapas diferentes são reunidas por identificador, mantendo as anotações.

O mapa lê `intransitabilidade_itaquera_final.geojson`,
`noticias_geolocalizadas.geojson` e `itaquera_network.geojson` quando disponíveis.
Na ausência desses produtos, não são inventadas coordenadas, fusões ou notas de confiança.
Selecione **Resultado da fusão** para desenhar os resultados finais. O mapa base usa
OpenStreetMap e requer internet; os dados, filtros e tabelas funcionam localmente.
Leaflet 1.9.4 está incluído em `frontend/vendor/`, com sua licença. As fontes Google
Fonts têm alternativas locais quando não há rede.

O painel é de consulta: não dispara o scraper nem altera os dados do pipeline.
As instruções das etapas estão na tela **Pipeline de dados** e nas seções acima.
Para verificar o adaptador sem dependências extras:

```powershell
python -m unittest discover -s tests -p test_dashboard.py -v
```

### Outras ferramentas

O GeoJSON abre diretamente no **QGIS** ou no **geojson.io**. Em Python:

```python
import geopandas as gpd

gdf = gpd.read_file("data/processed/intransitabilidade_itaquera_final.geojson")
gdf.explore(column="status_fusao")  # requer folium e mapclassify
```

## Limitações

- **Recorte pequeno:** 2 dias e 1 distrito. Os números acima descrevem esse recorte e não permitem generalizar.
- **A única confirmação dupla não é independente.** O corpus de notícias processado contém um único texto, que é um boletim do próprio CGE. A lógica de dupla confirmação funciona, mas ainda não foi exercitada com uma reportagem independente que cite um alagamento.
- **Casamento por proximidade, não por nome de via.** A ocorrência confirmada liga a Rua Cunha Porã (texto) à Av. Itaquera (CGE) porque as geometrias ficam a menos de 300 m e os horários se sobrepõem. É uma hipótese do método.
- **Primeiro casamento vence.** Cada notícia é associada ao primeiro registro do CGE que satisfaz as duas condições; outros candidatos ficam como `APENAS_CGE`.
- **Buffer e confiança são parâmetros iniciais**, sem calibração contra dados anotados.
- **Coleta de notícias sem filtro de relevância.** A coleta por palavras-chave pode trazer textos fora do tema (por exemplo, uma matéria sobre um show que menciona "chuva" no título de uma música).

## Próximos passos

- Filtrar as notícias por janela de datas e por vocabulário de alagamento antes do NER.
- Ampliar o corpus de notícias e o intervalo de datas do CGE.
- Permitir mais de um casamento por notícia e registrar a distância e o intervalo de sobreposição.
- Testes de regressão cobrindo a leitura do CSV do CGE e das entidades do NER.

## Fontes

- Pontos de alagamento CGE/PMSP: [arquivo histórico de chuva do SAISP](https://www.saisp.br/historic/) (boletins operados pela Fundação Centro Tecnológico de Hidráulica; pontos fornecidos pelo CGE/PMSP).
- Boletim usado como texto de exemplo: [notícia CGE nº 47619](https://cge.prefeitura.sp.gov.br/v3/noticias.jsp?id=47619).
- Malha viária: © colaboradores do [OpenStreetMap](https://www.openstreetmap.org/copyright) (ODbL).

Desenvolvido por [yanpefnsc](https://github.com/yanpefnsc), [Hyak00](https://github.com/Hyak00) e [SrPoggers](https://github.com/YoshiroD).
