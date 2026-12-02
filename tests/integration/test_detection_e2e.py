import pytest

from radahn.domain.models import Severity


def _inc(result, host, metric=None, sev=None):
    inc = result.incidents[result.incidents["dispositivo"] == host]
    if metric:
        inc = inc[inc["metric"] == metric]
    if sev is not None:
        inc = inc[inc["sev_rank"] == sev]
    return inc


def test_inventory(seeded):
    _, r = seeded
    assert (r.devices["is_known"] == 1).sum() == 7 and (r.devices["status"] == "Desconhecido").sum() == 1


def test_detects_exfiltration_dns_burst_and_new_device(seeded):
    _, r = seeded
    assert not _inc(r, "camera-quintal", "bytes_sent", Severity.CRITICAL).empty
    assert not _inc(r, "pc-desktop", "dns_queries", Severity.CRITICAL).empty
    assert not _inc(r, "dispositivo-desconhecido", "novo_dispositivo").empty


def test_unknown_device_never_normal(seeded):
    _, r = seeded
    assert r.devices.set_index("hostname").loc["dispositivo-desconhecido", "sev_rank"] >= Severity.ATTENTION


def test_low_false_positive_rate_on_clean_devices(seeded):
    _, r = seeded
    clean = [m for m, n in r.names.items() if n in ("notebook-trabalho", "smartphone-ana", "console-jogos")]
    assert (r.scores[r.scores["mac"].isin(clean)]["sev_rank"] > 0).mean() < 0.02


def test_events_persisted_in_db(seeded):
    c, r = seeded
    assert len(c.events.list()) == len(r.events) > 0


def test_advance_with_anomaly_and_authorize_flow(container):
    container.demo.seed(seed=1)
    container.demo.advance(4, ["exfiltracao"])
    r = container.detection.analyze(6)
    assert not _inc(r, "camera-quintal", "bytes_sent").empty
    rogue = "02:DE:AD:BE:EF:99"
    container.device_service.authorize(rogue)
    r2 = container.detection.analyze(6)
    assert r2.devices.set_index("mac").loc[rogue, "status"] == "Em aprendizado"


def test_analysis_on_empty_db_returns_none(container):
    assert container.detection.analyze(24) is None
