import pandas as pd

from radahn.domain.models import Sample


def _sample(ts, mac="m1", ip="10.0.0.1"):
    return Sample(pd.Timestamp(ts).to_pydatetime(), mac, "host", ip, "PC", 1, 2, 3, 4)


def test_migration_sets_schema_version(container):
    assert container.db.schema_version() >= 1


def test_new_device_detected_once_and_enters_unknown(container):
    assert container.ingestion.ingest([_sample("2026-01-01 10:00")]) == ["m1"]
    assert container.ingestion.ingest([_sample("2026-01-01 10:15")]) == []
    d = container.devices.list()
    assert len(d) == 1 and d["is_known"].iloc[0] == 0
    container.device_service.authorize("m1")
    assert container.devices.list()["is_known"].iloc[0] == 1


def test_traffic_range_query_and_purge(container):
    container.ingestion.ingest([_sample(f"2026-01-0{d} 10:00") for d in (1, 2, 3, 4)])
    assert len(container.traffic.load(start=pd.Timestamp("2026-01-02"), end=pd.Timestamp("2026-01-03 23:59"))) == 2
    assert container.traffic.latest_ts() == pd.Timestamp("2026-01-04 10:00")
    assert container.traffic.purge_before(pd.Timestamp("2026-01-03")) == 2
    assert len(container.traffic.load()) == 2


def test_data_version_changes_with_data(container):
    v0 = container.db.data_version()
    container.ingestion.ingest([_sample("2026-01-01 10:00")])
    assert container.db.data_version() != v0


def test_events_replace_since(container):
    ev = pd.DataFrame([dict(ts=pd.Timestamp("2026-01-01 10:00"), mac="m1", sev_rank=2, metric="bytes_sent",
                            actual=5.0, expected=1.0, z_score=6.0, message="x")])
    container.events.replace_since(pd.Timestamp("2026-01-01"), ev)
    container.events.replace_since(pd.Timestamp("2026-01-01"), ev)      # idempotente
    assert len(container.events.list()) == 1
