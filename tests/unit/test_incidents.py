import pandas as pd

from radahn.application.incidents import group_incidents


def test_consecutive_events_merge_and_gaps_split():
    t = pd.Timestamp("2026-01-01 10:00")
    step = pd.Timedelta(minutes=15)
    rows = [dict(ts=t + i * step, mac="a", metric="bytes_sent", sev_rank=1 + (i == 1), actual=10.0 * i,
                 expected=1.0, z_score=3.0 + i, message="") for i in (0, 1, 2, 6)]   # 0-2 juntos, 6 separado
    inc = group_incidents(pd.DataFrame(rows), 15)
    assert len(inc) == 2
    assert inc.iloc[0]["sev_rank"] == 2 and inc.iloc[0]["intervalos"] == 3


def test_empty():
    assert group_incidents(pd.DataFrame(columns=["ts", "mac", "metric", "sev_rank", "actual", "z_score"]), 15).empty
