"""Modelos e vocabulário do domínio. Não importa nada de infraestrutura/UI.

Séries temporais trafegam como DataFrames (vetorizado = rápido); as colunas esperadas
estão documentadas nas constantes *_COLUMNS abaixo.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import IntEnum

import pandas as pd

METRICS = ("bytes_sent", "bytes_recv", "connections", "dns_queries")
METRIC_LABELS = {
    "bytes_sent": "Bytes enviados",
    "bytes_recv": "Bytes recebidos",
    "connections": "Conexões",
    "dns_queries": "Consultas DNS",
    "novo_dispositivo": "Novo dispositivo",
}
NEW_DEVICE_METRIC = "novo_dispositivo"

STATUS_KNOWN, STATUS_UNKNOWN, STATUS_LEARNING = "Conhecido", "Desconhecido", "Em aprendizado"

# Saída do modelo (formato longo: 1 linha por intervalo x métrica)
SCORE_COLUMNS = ["ts", "mac", "metric", "actual", "expected", "upper_att", "upper_crit", "z", "sigma"]
# Saída das regras: cada achado tem severidade e diz se vira evento persistido
FINDING_COLUMNS = ["ts", "mac", "metric", "sev_rank", "actual", "expected", "z_score", "message", "persist"]
# Eventos persistidos = achados com persist=True (sem a coluna persist)
EVENT_COLUMNS = [c for c in FINDING_COLUMNS if c != "persist"]


class Severity(IntEnum):
    NORMAL = 0
    ATTENTION = 1
    CRITICAL = 2

    @property
    def label(self) -> str:
        return {0: "Normal", 1: "Atenção", 2: "Crítico"}[int(self)]


@dataclass(frozen=True)
class Sample:
    """Uma observação de um dispositivo num intervalo (contrato de TODO coletor)."""
    ts: datetime
    mac: str
    hostname: str
    ip: str
    device_type: str
    bytes_sent: int
    bytes_recv: int
    connections: int
    dns_queries: int


@dataclass(frozen=True)
class Device:
    mac: str
    hostname: str
    ip: str
    device_type: str
    first_seen: datetime
    last_seen: datetime
    is_known: bool = False


@dataclass
class AnalysisResult:
    window_start: pd.Timestamp
    window_end: pd.Timestamp
    devices: pd.DataFrame     # inventário + status + totais da janela + sev_rank
    scores: pd.DataFrame      # real x previsto dos conhecidos (+ sev_rank)
    timeline: pd.DataFrame    # (ts, mac, sev_rank) p/ heatmap, inclui desconhecidos
    events: pd.DataFrame      # EVENT_COLUMNS
    incidents: pd.DataFrame   # eventos consecutivos agrupados
    names: dict               # mac -> hostname
    train_points: int
    elapsed_s: float
