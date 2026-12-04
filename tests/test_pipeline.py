from __future__ import annotations

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from src.cge.download import parse_report
from src.ner.entities import extract_entities
from src.spatial.matcher import melhor_correspondencia, normalizar_logradouro
from src.temporal.normalize import normalize_temporal_expression, processar_noticias_temporais
from web_server import load_dashboard

SP_TZ = ZoneInfo("America/Sao_Paulo")


def test_matcher_prefers_exact_full_name_over_earlier_nucleus_match() -> None:
    candidatos = ["RUA ITAQUERA", "ESTRADA ITAQUERA"]
    cand, score = melhor_correspondencia("Estrada Itaquera", candidatos)
    assert cand == "ESTRADA ITAQUERA"
    assert score == 1.0


def test_matcher_normalizes_abbreviations() -> None:
    assert normalizar_logradouro("Av. Miguel Ignácio Curi") == "AVENIDA MIGUEL IGNACIO CURI"


def test_cge_parse_report_handles_non_iso_end_time() -> None:
    html = """
    <html><body>
      <p>17/01/2024 Itaquera Local: AV ITAQUERA Referência: RUA CUNHA PORA Sentido: CENTRO Início: 16:25:00 Término: Em andamento Observação: Intransitável</p>
    </body></html>
    """
    rows = parse_report(html, "https://www.saisp.br/historic/202401/dia17/")
    assert len(rows) == 1
    assert rows[0]["via_registrada"] == "AV ITAQUERA"
    assert rows[0]["data_hora_inicio"].startswith("2024-01-17T16:25:00")
    assert rows[0]["data_hora_fim"] == ""


def test_temporal_invalid_explicit_day_falls_back_cleanly() -> None:
    anchor = datetime(2024, 3, 1, 10, 0, tzinfo=SP_TZ)
    res = normalize_temporal_expression("quinta-feira (30)", anchor)
    assert res["start"].startswith("2024-02-29")


def test_temporal_fallback_window_contains_details(tmp_path: Path) -> None:
    src = tmp_path / "anotadas.jsonl"
    dst = tmp_path / "temporais.jsonl"
    src.write_text('{"id": "1", "date": "2024-01-17T18:00:00-03:00", "body": "Sem hora."}\n', encoding="utf-8")

    processar_noticias_temporais(str(src), str(dst))
    output = dst.read_text(encoding="utf-8")
    assert '"detalhes"' in output
    assert "2024-01-17T16:00:00-03:00" in output


def test_ner_extracts_street_and_reference() -> None:
    res = extract_entities("Alagamento na Avenida Itaquera próximo ao Shopping Metrô Itaquera.")
    streets = [e["text"] for e in res["LOGRADOURO"]]
    landmarks = [e["text"] for e in res["PONTO_DE_REFERENCIA"]]
    assert any("Avenida Itaquera" in s for s in streets)
    assert any("Shopping Metrô Itaquera" in lm for lm in landmarks)


def test_dashboard_merges_raw_before_processed(tmp_path: Path) -> None:
    (tmp_path / "raw").mkdir()
    (tmp_path / "processed").mkdir()
    (tmp_path / "raw" / "raw_news.jsonl").write_text(
        '{"id": "x1", "title": "Original", "body": "Corpo original"}\n',
        encoding="utf-8",
    )
    (tmp_path / "processed" / "noticias_anotadas.jsonl").write_text(
        '{"id": "x1", "title": "Enriquecido", "entities": {"LOGRADOURO": []}}\n',
        encoding="utf-8",
    )
    data = load_dashboard(tmp_path)
    assert len(data["articles"]) == 1
    assert data["articles"][0]["raw"]["title"] == "Enriquecido"
    assert "entities" in data["articles"][0]["raw"]
