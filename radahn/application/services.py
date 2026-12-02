"""Casos de uso. Dependem apenas de ports (domain/ports.py), nunca de SQLite/Streamlit."""
from __future__ import annotations

import logging
import time
from typing import Callable, Sequence

import pandas as pd

from ..domain.models import (EVENT_COLUMNS, METRICS, STATUS_KNOWN, STATUS_LEARNING,
                             STATUS_UNKNOWN, AnalysisResult, Sample, Severity)
from ..domain.ports import BaselineModel, DeviceRepository, EventRepository, Rule, TrafficRepository
from ..settings import Settings
from .incidents import group_incidents
from .rules import RuleContext, run_rules

log = logging.getLogger(__name__)


class IngestionService:
    """Recebe amostras de qualquer coletor, registra dispositivos novos e grava o tráfego."""

    def __init__(self, devices: DeviceRepository, traffic: TrafficRepository):
        self.devices, self.traffic = devices, traffic

    def ingest(self, samples: Sequence[Sample]) -> list[str]:
        if not samples:
            return []
        new_macs = self.devices.upsert_seen(samples)
        self.traffic.add(samples)
        for mac in new_macs:
            log.warning("Novo dispositivo detectado: %s", mac)
        log.info("Ingeridas %d amostras", len(samples))
        return new_macs


class DeviceService:
    def __init__(self, devices: DeviceRepository):
        self.devices = devices

    def list(self) -> pd.DataFrame:
        return self.devices.list()

    def authorize(self, mac: str) -> None:
        """O dono confirma que o dispositivo é dele (passa a ser aprendido pelo modelo)."""
        self.devices.mark_known(mac)
        log.info("Dispositivo autorizado: %s", mac)


class MaintenanceService:
    def __init__(self, traffic: TrafficRepository, retention_days: int):
        self.traffic, self.retention_days = traffic, retention_days

    def purge_old(self, days: int | None = None) -> int:
        end = self.traffic.latest_ts()
        if end is None:
            return 0
        n = self.traffic.purge_before(end - pd.Timedelta(days=days or self.retention_days))
        log.info("Retenção: %d linhas antigas removidas", n)
        return n


class DetectionService:
    """Pipeline: carrega janela -> treina baseline -> pontua -> aplica regras -> persiste."""

    def __init__(self, devices: DeviceRepository, traffic: TrafficRepository, events: EventRepository,
                 model_factory: Callable[[], BaselineModel], rules: Sequence[Rule], settings: Settings):
        self.devices, self.traffic, self.events = devices, traffic, events
        self.model_factory, self.rules, self.settings = model_factory, rules, settings

    def analyze(self, window_hours: int = 24, persist: bool = True) -> AnalysisResult | None:
        t0 = time.perf_counter()
        window_end = self.traffic.latest_ts()
        if window_end is None:
            return None
        window_start = window_end - pd.Timedelta(hours=window_hours)
        lookback = window_start - pd.Timedelta(days=self.settings.detection.train_lookback_days)

        devices = self.devices.list()
        traffic = self.traffic.load(start=lookback, end=window_end)   # só o necessário
        known = set(devices.loc[devices["is_known"] == 1, "mac"])

        train = traffic[(traffic["ts"] <= window_start) & traffic["mac"].isin(known)]
        test = traffic[traffic["ts"] > window_start]
        model = self.model_factory().fit(train)

        scores = model.score(test[test["mac"].isin(known)])
        unknown_traffic = test[~test["mac"].isin(known)]
        findings = run_rules(self.rules, RuleContext(scores, unknown_traffic, devices, window_start))

        # severidade por linha de score (p/ marcadores) e por (ts, dispositivo) (p/ heatmap)
        key = ["ts", "mac", "metric"]
        if findings.empty:
            scores["sev_rank"] = 0
            ranks = pd.DataFrame(columns=["ts", "mac", "sev_rank"])
        else:
            per_row = findings.groupby(key, as_index=False)["sev_rank"].max()
            scores = scores.merge(per_row, on=key, how="left")
            scores["sev_rank"] = scores["sev_rank"].fillna(0).astype(int)
            ranks = findings.groupby(["ts", "mac"], as_index=False)["sev_rank"].max()
        keys = pd.concat([test[test["mac"].isin(known)][["ts", "mac"]],
                          unknown_traffic[["ts", "mac"]]]).drop_duplicates()
        timeline = keys.merge(ranks, on=["ts", "mac"], how="left")
        timeline["sev_rank"] = timeline["sev_rank"].fillna(0).astype(int)

        events = (findings[findings["persist"]][EVENT_COLUMNS].sort_values("ts").reset_index(drop=True)
                  if not findings.empty else pd.DataFrame(columns=EVENT_COLUMNS))
        if persist:
            self.events.replace_since(window_start, events)

        names = devices.set_index("mac")["hostname"].to_dict()
        incidents = group_incidents(events, self.settings.interval_minutes)
        incidents["dispositivo"] = incidents["mac"].map(names)

        result = AnalysisResult(
            window_start, window_end, self._summarize(devices, test, timeline, model), scores,
            timeline, events, incidents, names, len(train), time.perf_counter() - t0)
        log.info("Análise: %d eventos, %d incidentes em %.2fs", len(events), len(incidents), result.elapsed_s)
        return result

    @staticmethod
    def _summarize(devices, test, timeline, model) -> pd.DataFrame:
        """Inventário + status + totais da janela."""
        devs = devices.merge(test.groupby("mac")[list(METRICS)].sum(), left_on="mac",
                             right_index=True, how="left")
        devs[list(METRICS)] = devs[list(METRICS)].fillna(0)
        worst = timeline.groupby("mac")["sev_rank"].max()
        devs["sev_rank"] = devs["mac"].map(worst).fillna(0).astype(int)
        unknown = devs["is_known"] == 0
        devs.loc[unknown, "sev_rank"] = devs.loc[unknown, "sev_rank"].clip(lower=int(Severity.ATTENTION))
        devs["status"] = STATUS_KNOWN
        devs.loc[unknown, "status"] = STATUS_UNKNOWN
        devs.loc[(~unknown) & (~devs["mac"].map(model.has_baseline)), "status"] = STATUS_LEARNING
        return devs
