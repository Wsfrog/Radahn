"""Engenharia de atributos: hora do dia (senos/cossenos) + fim de semana."""
from __future__ import annotations

import numpy as np
import pandas as pd


def build_features(ts: pd.Series, n_harmonics: int) -> np.ndarray:
    ts = pd.to_datetime(ts)
    hour = (ts.dt.hour + ts.dt.minute / 60).to_numpy()
    angle = 2 * np.pi * hour / 24
    cols = []
    for k in range(1, n_harmonics + 1):
        cols += [np.sin(k * angle), np.cos(k * angle)]
    cols.append((ts.dt.dayofweek >= 5).to_numpy().astype(float))
    return np.column_stack(cols)
