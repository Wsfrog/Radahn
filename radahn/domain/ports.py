"""Contratos (Protocols) entre as camadas. O núcleo depende SÓ destas interfaces,
então trocar SQLite por Postgres, o coletor simulado por um real ou a regressão por
outro modelo não exige mexer nos serviços."""
from __future__ import annotations

from datetime import datetime
from typing import Optional, Protocol, Sequence

import pandas as pd

from .models import Device, Sample


class Collector(Protocol):
    def collect(self, ts: datetime, **context) -> list[Sample]: ...


class DeviceRepository(Protocol):
    def upsert_seen(self, samples: Sequence[Sample]) -> list[str]:
        """Registra/atualiza dispositivos vistos; devolve MACs NOVOS (nunca vistos)."""
    def add(self, device: Device) -> None: ...
    def list(self) -> pd.DataFrame: ...
    def mark_known(self, mac: str) -> None: ...


class TrafficRepository(Protocol):
    def add(self, samples: Sequence[Sample]) -> None: ...
    def load(self, start: Optional[pd.Timestamp] = None, end: Optional[pd.Timestamp] = None) -> pd.DataFrame: ...
    def latest_ts(self) -> Optional[pd.Timestamp]: ...
    def purge_before(self, ts: pd.Timestamp) -> int: ...


class EventRepository(Protocol):
    def replace_since(self, since: pd.Timestamp, events: pd.DataFrame) -> None: ...
    def list(self, since: Optional[pd.Timestamp] = None) -> pd.DataFrame: ...


class BaselineModel(Protocol):
    def fit(self, train: pd.DataFrame) -> "BaselineModel": ...
    def score(self, df: pd.DataFrame) -> pd.DataFrame: ...
    def has_baseline(self, mac: str) -> bool: ...


class Rule(Protocol):
    """Uma regra transforma o contexto em achados (FINDING_COLUMNS)."""
    name: str
    def evaluate(self, ctx) -> pd.DataFrame: ...
