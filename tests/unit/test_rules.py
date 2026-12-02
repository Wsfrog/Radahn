import numpy as np
import pandas as pd

from radahn.application.rules import NewDeviceRule, RuleContext, UnknownDeviceTrafficRule, ZScoreRule, run_rules
from radahn.domain.models import SCORE_COLUMNS, Severity
from radahn.settings import DetectionSettings

CFG = DetectionSettings()
T0 = pd.Timestamp("2026-01-01 10:00")


def _scores(rows):
    return pd.DataFrame([dict(ts=T0, mac="m1", metric=m, actual=a, expected=e, upper_att=0, upper_crit=0,
                              z=z, sigma=0.2) for m, a, e, z in rows], columns=SCORE_COLUMNS)


def _ctx(scores=None, unknown=None, devices=None):
    return RuleContext(scores if scores is not None else _scores([]),
                       unknown if unknown is not None else pd.DataFrame(),
                       devices if devices is not None else pd.DataFrame(columns=["mac", "ip", "is_known", "first_seen"]),
                       T0 - pd.Timedelta(hours=1))


def test_zscore_levels_and_filters():
    sc = _scores([("bytes_sent", 100e6, 10e6, 3.5),     # Atenção
                  ("bytes_recv", 900e6, 10e6, 6.0),     # Crítico
                  ("dns_queries", 40, 30, 8.0),         # z alto, mas delta < 30 -> ignorado
                  ("connections", 500, np.nan, np.nan),  # sem baseline -> ignorado
                  ("bytes_sent", 11e6, 10e6, 1.0)])     # normal
    f = ZScoreRule(CFG).evaluate(_ctx(scores=sc))
    assert sorted(f["sev_rank"]) == [Severity.ATTENTION, Severity.CRITICAL]
    assert f["persist"].all()


def test_unknown_traffic_attention_not_persisted_critical_persisted():
    traffic = pd.DataFrame([dict(ts=T0, mac="x", bytes_sent=1e6, bytes_recv=1e6, connections=1, dns_queries=1),
                            dict(ts=T0, mac="x", bytes_sent=50e6, bytes_recv=1e6, connections=1, dns_queries=1)])
    f = UnknownDeviceTrafficRule(CFG).evaluate(_ctx(unknown=traffic))
    crit = f[f["sev_rank"] == Severity.CRITICAL]
    assert len(crit) == 1 and crit["persist"].all() and crit["metric"].iloc[0] == "bytes_sent"
    assert not f[f["sev_rank"] == Severity.ATTENTION]["persist"].any()


def test_new_device_rule_only_unknown_inside_window():
    d = pd.DataFrame([dict(mac="a", ip="1", is_known=0, first_seen=T0),
                      dict(mac="b", ip="2", is_known=1, first_seen=T0),
                      dict(mac="c", ip="3", is_known=0, first_seen=T0 - pd.Timedelta(days=3))])
    f = NewDeviceRule().evaluate(_ctx(devices=d))
    assert list(f["mac"]) == ["a"]


def test_run_rules_empty():
    assert run_rules([ZScoreRule(CFG)], _ctx()).empty
