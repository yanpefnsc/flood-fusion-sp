from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set
from zoneinfo import ZoneInfo

import geopandas as gpd
import pandas as pd
from shapely.geometry import mapping

from src.spatial.geocode import ItaqueraGeocoder

SP_TZ = ZoneInfo("America/Sao_Paulo")


def _extrair_campo(row: pd.Series, *nomes: str, padrao: Any = "") -> Any:
    colunas_map = {str(k).lower().strip(): k for k in row.index}
    for n in nomes:
        chave = n.lower().strip()
        if chave in colunas_map:
            val = row[colunas_map[chave]]
            if pd.notna(val):
                return val
    return padrao


def _montar_timestamp(row: pd.Series, campo_completo: str, campo_data: str, campo_hora: str) -> datetime:
    val_completo = _extrair_campo(row, campo_completo)
    if val_completo:
        ts = pd.to_datetime(val_completo)
        if ts.tzinfo is None:
            return ts.tz_localize(SP_TZ).astimezone(timezone.utc)
        return ts.astimezone(timezone.utc)

    val_data = _extrair_campo(row, campo_data, "data", "date", "dia")
    if not val_data:
        raise ValueError(f"CGE sem coluna de data reconhecida, colunas: {list(row.index)}")
    val_hora = _extrair_campo(row, campo_hora, "hora", "horario", "time", padrao="00:00:00")

    ts = pd.to_datetime(f"{val_data} {val_hora}".strip())
    if ts.tzinfo is None:
        return ts.tz_localize(SP_TZ).astimezone(timezone.utc)
    return ts.astimezone(timezone.utc)


def _parse_iso_utc(raw: Any) -> Optional[datetime]:
    if raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return None
    text = str(raw).strip()
    if not text:
        return None
    dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=SP_TZ)
    return dt.astimezone(timezone.utc)


def _montar_timestamp_opcional(
    row: pd.Series, campo_completo: str, campo_data: str, campo_hora: str
) -> Optional[datetime]:
    val_completo = _extrair_campo(row, campo_completo)
    if val_completo:
        ts = pd.to_datetime(val_completo)
        if ts.tzinfo is None:
            return ts.tz_localize(SP_TZ).astimezone(timezone.utc)
        return ts.astimezone(timezone.utc)

    val_data = _extrair_campo(row, campo_data, "data", "date", "dia")
    val_hora = _extrair_campo(row, campo_hora, "hora", "horario", "time", padrao="")
    if not val_data or not str(val_hora).strip():
        return None

    ts = pd.to_datetime(f"{val_data} {val_hora}".strip())
    if ts.tzinfo is None:
        return ts.tz_localize(SP_TZ).astimezone(timezone.utc)
    return ts.astimezone(timezone.utc)


def carregar_e_padronizar_cge(csv_path: str, geocoder: ItaqueraGeocoder) -> gpd.GeoDataFrame:
    df = pd.read_csv(csv_path, encoding="utf-8-sig")
    features: List[Dict[str, Any]] = []

    for idx, row in df.iterrows():
        status = str(_extrair_campo(row, "status_intransitabilidade", "status", padrao="Intransitável"))
        if "intransit" not in status.lower():
            continue

        t_inicio = _montar_timestamp(row, "data_hora_inicio", "data_inicio", "horario_inicio")
        t_fim = _montar_timestamp_opcional(row, "data_hora_fim", "data_fim", "horario_termino")

        logradouro_cge = str(_extrair_campo(row, "via_registrada", "logradouro", "via", "rua", "endereco"))
        geom, conf, metodo = geocoder.geocodificar_entidade(logradouro_cge)

        feature = {
            "type": "Feature",
            "geometry": mapping(geom),
            "properties": {
                "id_origem": f"cge_{idx}",
                "fonte": "CGE",
                "inicio_evento": t_inicio.isoformat(),
                "fim_evento": t_fim.isoformat() if t_fim else "",
                "logradouro": logradouro_cge,
                "sentido": _extrair_campo(row, "sentido", padrao=""),
                "status_via": status,
                "confianca_espacial": conf,
            },
        }
        features.append(feature)

    if not features:
        return gpd.GeoDataFrame(columns=["geometry"], geometry="geometry", crs="EPSG:4326")
    return gpd.GeoDataFrame.from_features(features, crs="EPSG:4326")


def executar_fusao(
    cge_csv_path: str = "data/processed/cge_itaquera.csv",
    noticias_geojson_path: str = "data/processed/noticias_geolocalizadas.geojson",
    output_geojson_path: str = "data/processed/intransitabilidade_itaquera_final.geojson",
    distancia_buffer_metros: float = 300.0,
    geocoder: Optional[ItaqueraGeocoder] = None,
) -> None:
    geocoder = geocoder or ItaqueraGeocoder()
    gdf_cge = carregar_e_padronizar_cge(cge_csv_path, geocoder)
    gdf_noticias = gpd.read_file(noticias_geojson_path)

    cge_m = gdf_cge.to_crs(epsg=31983) if not gdf_cge.empty else gdf_cge
    noticias_m = gdf_noticias.to_crs(epsg=31983) if not gdf_noticias.empty else gdf_noticias

    cge_casados: Set[Any] = set()
    registros_finais: List[Dict[str, Any]] = []

    for _, notic in noticias_m.iterrows():
        t_ini_n = _parse_iso_utc(notic.get("inicio_evento"))
        t_fim_n = _parse_iso_utc(notic.get("fim_evento"))
        if t_ini_n is None or t_fim_n is None:
            continue

        buffer_geom = notic.geometry.buffer(distancia_buffer_metros)
        casamento_encontrado = False

        for c_idx, cge in cge_m.iterrows():
            t_ini_c = _parse_iso_utc(cge.get("inicio_evento"))
            t_fim_c = _parse_iso_utc(cge.get("fim_evento"))
            if t_ini_c is None:
                continue

            overlap_temporal = (
                t_fim_n >= t_ini_c if t_fim_c is None else max(t_ini_n, t_ini_c) <= min(t_fim_n, t_fim_c)
            )
            intersecao_espacial = buffer_geom.intersects(cge.geometry)

            if overlap_temporal and intersecao_espacial:
                cge_casados.add(c_idx)
                casamento_encontrado = True
                fim_combinado = t_fim_n if t_fim_c is None else max(t_fim_n, t_fim_c)

                registros_finais.append({
                    "geometry": notic.geometry,
                    "logradouro": notic.get("logradouro_extraido") or cge.get("logradouro"),
                    "inicio_evento": min(t_ini_n, t_ini_c).isoformat(),
                    "fim_evento": fim_combinado.isoformat(),
                    "status_fusao": "CONFIRMADO_DUPLO",
                    "fontes": "G1+CGE",
                    "confianca_geral": 1.0,
                })
                break

        if not casamento_encontrado:
            registros_finais.append({
                "geometry": notic.geometry,
                "logradouro": notic.get("logradouro_extraido"),
                "inicio_evento": t_ini_n.isoformat(),
                "fim_evento": t_fim_n.isoformat(),
                "status_fusao": "APENAS_MIDIA",
                "fontes": "G1",
                "confianca_geral": float(notic.get("confianca_espacial", 0.5)),
            })

    for c_idx, cge in cge_m.iterrows():
        if c_idx not in cge_casados:
            t_ini_c = _parse_iso_utc(cge.get("inicio_evento"))
            t_fim_c = _parse_iso_utc(cge.get("fim_evento"))
            registros_finais.append({
                "geometry": cge.geometry,
                "logradouro": cge.get("logradouro"),
                "inicio_evento": t_ini_c.isoformat() if t_ini_c else "",
                "fim_evento": t_fim_c.isoformat() if t_fim_c else "",
                "status_fusao": "APENAS_CGE",
                "fontes": "CGE",
                "confianca_geral": 0.85,
            })

    if registros_finais:
        gdf_resultado = gpd.GeoDataFrame(registros_finais, crs=31983).to_crs(epsg=4326)
    else:
        gdf_resultado = gpd.GeoDataFrame(columns=["geometry"], geometry="geometry", crs="EPSG:4326")
    dst = Path(output_geojson_path)
    dst.parent.mkdir(parents=True, exist_ok=True)
    gdf_resultado.to_file(dst, driver="GeoJSON")


if __name__ == "__main__":
    executar_fusao()