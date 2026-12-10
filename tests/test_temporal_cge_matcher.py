from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from src.cge.download import parse_report
from src.spatial.matcher import melhor_correspondencia, normalizar_logradouro
from src.temporal.normalize import normalize_temporal_expression

SP_TZ = ZoneInfo("America/Sao_Paulo")


def test_resolve_month_boundary_parenthetical_weekday():
    anchor = datetime(2024, 2, 2, 10, 0, tzinfo=SP_TZ)
    res = normalize_temporal_expression("na quarta-feira (31)", anchor)
    assert res["start"].startswith("2024-01-31")


def test_uppercase_clock_precision_and_no_day_shift():
    anchor = datetime(2024, 1, 18, 10, 0, tzinfo=SP_TZ)
    res = normalize_temporal_expression("às 18H30", anchor)
    assert res["start"] == "2024-01-18T18:30:00-03:00"
    assert res["precision"] == "minute"


def test_parse_report_handles_ongoing_cge_event():
    html = (
        "<p>17/01/2024 Itaquera Local: AV ITAQUERA Referência: R CAMPINAS "
        "Sentido: AMBOS Início: 16:18:00 Término: Em andamento Observação: Intransitável</p>"
    )
    records = parse_report(html, "https://www.saisp.br/historic/202401/dia17/")
    assert len(records) == 1
    assert records[0]["via_registrada"] == "AV ITAQUERA"
    assert records[0]["data_hora_fim"] == ""


def test_normalizar_logradouro_ignores_stringified_none_and_nan():
    assert normalizar_logradouro("None") == ""
    assert normalizar_logradouro("nan") == ""
    assert normalizar_logradouro(None) == ""
    assert normalizar_logradouro("Av. Itaquera") == "AVENIDA ITAQUERA"


def test_melhor_correspondencia_matches_core_name():
    match, score = melhor_correspondencia("Rua Cunha Porã", ["RUA CUNHA PORA", "AVENIDA ARICANDUVA"])
    assert match == "RUA CUNHA PORA"
    assert score == 1.0
