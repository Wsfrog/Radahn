import numpy as np
import pandas as pd
import pytest

from radahn.domain.models import METRICS
from radahn.ml import MODEL_REGISTRY, create_model
from radahn.settings import DetectionSettings

CFG = DetectionSettings()


def _traffic(days=6, seed=0):
    rng = np.random.default_rng(seed)
    ts = pd.date_range("2026-01-05", periods=days * 96, freq="15min")
    hour = ts.hour + ts.minute / 60
    base = np.exp(14 + 2 * np.sin(2 * np.pi * (hour - 6) / 24))
    df = pd.DataFrame({"ts": ts, "mac": "m1"})
    for m in METRICS:
        df[m] = (base * rng.lognormal(0, 0.15, len(ts))).astype(int)
    return df


@pytest.mark.parametrize("name", sorted(MODEL_REGISTRY))
def test_models_learn_daily_pattern_and_flag_spike(name):
    df = _traffic()
    train, test = df.iloc[:-96].copy(), df.iloc[-96:].copy()
    test.loc[test.index[40], "bytes_sent"] *= 20
    model = create_model(DetectionSettings(model=name)).fit(train)
    assert model.has_baseline("m1")
    s = model.score(test)
    ok = s[(s["metric"] == "bytes_sent")].reset_index(drop=True)
    assert ok.loc[40, "z"] > CFG.z_critical
    assert (ok["z"].drop(40).abs() < 4.5).all()          # o resto fica dentro do padrão


def test_insufficient_history_has_no_baseline():
    model = create_model(CFG).fit(_traffic().iloc[:50])
    assert not model.has_baseline("m1")


def test_unknown_model_name_raises():
    with pytest.raises(ValueError):
        create_model(DetectionSettings(model="nope"))
