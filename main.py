from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from src.temporal.normalize import processar_noticias_temporais
from src.spatial.geocode import ItaqueraGeocoder, geocodificar_noticias
from src.spatial.fusion import executar_fusao


def main() -> None:
    parser = argparse.ArgumentParser(description="Executa a esteira completa do Flood Fusion SP.")
    parser.add_argument("--force", action="store_true", help="Reexecuta coleta, CGE e NER mesmo que os arquivos já existam.")
    args = parser.parse_args()

    caminho_raw = Path("data/raw/noticias_itaquera.jsonl")
    caminho_anotadas = Path("data/processed/noticias_anotadas.jsonl")
    caminho_temporais = Path("data/processed/noticias_temporais.jsonl")
    caminho_geo = Path("data/processed/noticias_geolocalizadas.geojson")
    caminho_cge = Path("data/processed/cge_itaquera.csv")
    caminho_final = Path("data/processed/intransitabilidade_itaquera_final.geojson")

    print("[1/5] A executar coleta de notícias (G1) e boletins CGE...")
    if args.force or not caminho_raw.exists():
        subprocess.run([sys.executable, "-m", "src.scraper.g1_scraper"], check=True)
    if args.force or not caminho_cge.exists():
        subprocess.run([sys.executable, "-m", "src.cge.download"], check=True)

    print("[2/5] A processar anotação de entidades nomeadas (NER)...")
    if args.force or not caminho_anotadas.exists():
        subprocess.run(
            [
                sys.executable,
                "-m",
                "src.ner.annotate",
                "--input",
                str(caminho_raw),
            ],
            check=True,
        )

    print("[3/5] A normalizar expressões temporais...")
    processar_noticias_temporais(
        input_path=str(caminho_anotadas),
        output_path=str(caminho_temporais),
    )

    geocoder = ItaqueraGeocoder()
    print("[4/5] A geocodificar logradouros na malha viária de Itaquera...")
    geocodificar_noticias(
        input_path=str(caminho_temporais),
        output_path=str(caminho_geo),
        geocoder=geocoder,
    )

    print("[5/5] A executar fusão multimodal espaço-temporal (G1 + CGE)...")
    executar_fusao(
        cge_csv_path=str(caminho_cge),
        noticias_geojson_path=str(caminho_geo),
        output_geojson_path=str(caminho_final),
        geocoder=geocoder,
    )

    print("Pipeline executado com sucesso de ponta a ponta.")


if __name__ == "__main__":
    main()