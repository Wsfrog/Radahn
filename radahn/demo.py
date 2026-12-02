"""Ferramentas de demonstração: popula o banco com histórico simulado e avança o tempo."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Callable

import pandas as pd

from .application.services import IngestionService
from .domain.models import Device
from .domain.ports import DeviceRepository, TrafficRepository
from .infrastructure.collectors.simulated import HISTORY_SCHEDULE, KNOWN_PROFILES, SimulatedCollector


class DemoService:
    def __init__(self, devices: DeviceRepository, traffic: TrafficRepository, ingestion: IngestionService,
                 reset_storage: Callable[[], None], interval_minutes: int = 15):
        self.devices, self.traffic, self.ingestion = devices, traffic, ingestion
        self.reset_storage, self.step = reset_storage, timedelta(minutes=interval_minutes)

    def seed(self, history_days: int = 8, seed: int | None = 42) -> None:
        """~8 dias de histórico terminando na última meia-noite; anomalias no último dia."""
        self.reset_storage()
        end = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        start = end - timedelta(days=history_days)
        for p in KNOWN_PROFILES:                    # inventário autorizado pelo dono
            self.devices.add(Device(p.mac, p.hostname, p.ip, p.device_type, start, start, True))
        active: dict[datetime, set] = {}
        for name, hour, n in HISTORY_SCHEDULE:
            t0 = end - timedelta(days=1) + timedelta(hours=hour)
            for i in range(n):
                active.setdefault(t0 + i * self.step, set()).add(name)
        sim, samples, ts = SimulatedCollector(seed), [], start
        while ts < end:
            samples += sim.collect(ts, scenarios=active.get(ts, ()))
            ts += self.step
        self.ingestion.ingest(samples)

    def advance(self, intervals: int = 4, scenarios=()) -> None:
        """Avança o tempo simulado N intervalos, opcionalmente injetando anomalias."""
        last = self.traffic.latest_ts()
        if last is None:
            raise RuntimeError("Sem dados: rode seed() primeiro.")
        sim, samples, ts = SimulatedCollector(), [], last.to_pydatetime() + self.step
        for _ in range(intervals):
            samples += sim.collect(ts, scenarios=scenarios)
            ts += self.step
        self.ingestion.ingest(samples)
