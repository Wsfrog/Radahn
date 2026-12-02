"""Regras de detecção plugáveis. Para criar uma nova: implemente `evaluate(ctx)`
devolvendo FINDING_COLUMNS e adicione-a à lista em container.py."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from ..domain.models import FINDING_COLUMNS, METRICS, NEW_DEVICE_METRIC, Severity
from ..formatting import fmt_value, metric_label
from ..settings import DetectionSettings


@dataclass
class RuleContext:
    scores: pd.DataFrame            # dispositivos conhecidos pontuados pelo modelo
    unknown_traffic: pd.DataFrame   # tráfego (formato largo) de dispositivos desconhecidos
    devices: pd.DataFrame
    window_start: pd.Timestamp


def empty_findings() -> pd.DataFrame:
    return pd.DataFrame(columns=FINDING_COLUMNS)


class ZScoreRule:
    """Conhecidos: z >= z_attention -> Atenção; z >= z_critical -> Crítico (só p/ cima),
    exigindo diferença absoluta mínima para ignorar ruído em volumes baixos."""
    name = "zscore"

    def __init__(self, cfg: DetectionSettings):
        self.cfg = cfg

    def evaluate(self, ctx: RuleContext) -> pd.DataFrame:
        sc = ctx.scores
        if sc.empty:
            return empty_findings()
        delta_ok = ((sc["actual"] - sc["expected"]) >= sc["metric"].map(self.cfg.min_abs_delta)).to_numpy()
        z = sc["z"].to_numpy()                      # NaN (sem baseline) nunca passa
        rank = np.zeros(len(sc), dtype=int)
        rank[(z >= self.cfg.z_attention) & delta_ok] = Severity.ATTENTION
        rank[(z >= self.cfg.z_critical) & delta_ok] = Severity.CRITICAL
        hit = rank > 0
        f = sc[hit]
        return pd.DataFrame({
            "ts": f["ts"].to_numpy(), "mac": f["mac"].to_numpy(), "metric": f["metric"].to_numpy(),
            "sev_rank": rank[hit], "actual": f["actual"].to_numpy(), "expected": f["expected"].to_numpy(),
            "z_score": f["z"].to_numpy(),
            "message": [f"{metric_label(m)}: {fmt_value(m, a)} real vs {fmt_value(m, e)} esperado (z={zz:.1f})"
                        for m, a, e, zz in zip(f["metric"], f["actual"], f["expected"], f["z"])],
            "persist": True})[FINDING_COLUMNS]


class UnknownDeviceTrafficRule:
    """Desconhecidos: todo intervalo é no mínimo Atenção; acima do limite fixo é Crítico.
    Só os Críticos viram evento (evita inundar a lista de alertas)."""
    name = "unknown_traffic"

    def __init__(self, cfg: DetectionSettings):
        self.cfg = cfg

    def evaluate(self, ctx: RuleContext) -> pd.DataFrame:
        t = ctx.unknown_traffic
        if t.empty:
            return empty_findings()
        parts = []
        for m in METRICS:
            limit = self.cfg.unknown_critical[m]
            actual = t[m].to_numpy(dtype=float)
            rank = np.where(actual >= limit, Severity.CRITICAL, Severity.ATTENTION)
            crit = rank == Severity.CRITICAL
            parts.append(pd.DataFrame({
                "ts": t["ts"].to_numpy(), "mac": t["mac"].to_numpy(), "metric": m, "sev_rank": rank,
                "actual": actual, "expected": np.nan, "z_score": np.nan,
                "message": [f"Dispositivo desconhecido: {metric_label(m)} {fmt_value(m, a)} "
                            f"(limite crítico {fmt_value(m, limit)})" if c else ""
                            for a, c in zip(actual, crit)],
                "persist": crit}))
        return pd.concat(parts, ignore_index=True)[FINDING_COLUMNS]


class NewDeviceRule:
    """Dispositivo não inventariado que apareceu dentro da janela -> Atenção."""
    name = "new_device"

    def evaluate(self, ctx: RuleContext) -> pd.DataFrame:
        d = ctx.devices
        new = d[(d["is_known"] == 0) & (d["first_seen"] > ctx.window_start)]
        if new.empty:
            return empty_findings()
        return pd.DataFrame({
            "ts": new["first_seen"].to_numpy(), "mac": new["mac"].to_numpy(), "metric": NEW_DEVICE_METRIC,
            "sev_rank": int(Severity.ATTENTION), "actual": np.nan, "expected": np.nan, "z_score": np.nan,
            "message": [f"Novo dispositivo não inventariado ({ip}) apareceu na rede" for ip in new["ip"]],
            "persist": True})[FINDING_COLUMNS]


def run_rules(rules, ctx: RuleContext) -> pd.DataFrame:
    frames = [f for f in (r.evaluate(ctx) for r in rules) if not f.empty]
    return pd.concat(frames, ignore_index=True) if frames else empty_findings()
