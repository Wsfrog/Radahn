"""Baseline de tráfego esperado com Regressão Linear (uma por dispositivo x métrica).

    log1p(tráfego) = b0 + Σ_k [a_k·sin(kθ) + c_k·cos(kθ)] + d·fim_de_semana,  θ = 2π·hora/24

Linear nos coeficientes; senos/cossenos só transformam a hora em atributos. O log1p
torna o ruído (proporcional ao volume) mais homogêneo e faz o efeito "×0,35 no fim de
semana" virar uma soma — por isso o z-score é comparável entre madrugada e pico.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression, Ridge

from ..domain.models import METRICS, SCORE_COLUMNS
from ..settings import DetectionSettings
from .features import build_features


class LinearBaseline:
    name = "linear"
    estimator_cls = LinearRegression          # subclasses trocam só o estimador

    def __init__(self, settings: DetectionSettings):
        self.cfg = settings
        self._fitted: dict[tuple[str, str], tuple[object, float]] = {}

    def _robust_fit(self, X: np.ndarray, y: np.ndarray):
        """Ajusta, mede σ, descarta pontos >3σ e repete (3x): anomalias presentes no
        histórico não "ensinam" ao modelo que aquilo é normal."""
        mask = np.ones(len(y), dtype=bool)
        for _ in range(3):
            est = self.estimator_cls().fit(X[mask], y[mask])
            resid = y - est.predict(X)
            sigma = max(float(resid[mask].std(ddof=1)), self.cfg.min_sigma)
            mask = np.abs(resid) <= 3 * sigma
        return est, sigma

    def fit(self, train: pd.DataFrame) -> "LinearBaseline":
        self._fitted.clear()
        for mac, g in train.groupby("mac"):
            if len(g) < self.cfg.min_train_points:
                continue                      # histórico insuficiente -> sem baseline
            X = build_features(g["ts"], self.cfg.n_harmonics)
            for metric in METRICS:
                y = np.log1p(g[metric].to_numpy(dtype=float))
                self._fitted[(mac, metric)] = self._robust_fit(X, y)
        return self

    def has_baseline(self, mac: str) -> bool:
        return all((mac, m) in self._fitted for m in METRICS)

    def score(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            return pd.DataFrame(columns=SCORE_COLUMNS)
        frames = []
        for mac, g in df.groupby("mac"):
            X = build_features(g["ts"], self.cfg.n_harmonics)
            for metric in METRICS:
                actual = g[metric].to_numpy(dtype=float)
                nan = np.full(len(g), np.nan)
                if (mac, metric) in self._fitted:
                    est, sigma = self._fitted[(mac, metric)]
                    pred = est.predict(X)
                    expected = np.clip(np.expm1(pred), 0, None)
                    z = (np.log1p(actual) - pred) / sigma
                    up_att = np.expm1(pred + self.cfg.z_attention * sigma)
                    up_crit = np.expm1(pred + self.cfg.z_critical * sigma)
                    sig = np.full(len(g), sigma)
                else:
                    expected = z = up_att = up_crit = sig = nan
                frames.append(pd.DataFrame({
                    "ts": g["ts"].to_numpy(), "mac": mac, "metric": metric, "actual": actual,
                    "expected": expected, "upper_att": up_att, "upper_crit": up_crit,
                    "z": z, "sigma": sig}))
        return pd.concat(frames, ignore_index=True)[SCORE_COLUMNS]


class RidgeBaseline(LinearBaseline):
    """Exemplo de extensão: mesma ideia, com regularização L2."""
    name = "ridge"
    estimator_cls = Ridge
