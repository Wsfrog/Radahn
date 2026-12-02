"""Coletor simulado (dados 100% fictícios): padrão diário, ruído multiplicativo,
fim de semana diferente e cenários de anomalia para demonstrar o detector."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

import numpy as np

from ...domain.models import METRICS, Sample
from .registry import register_collector


@dataclass(frozen=True)
class DeviceProfile:
    mac: str
    hostname: str
    ip: str
    device_type: str
    pattern: str            # work | evening | phone | always
    weekend_factor: float
    sent: float             # pico por intervalo
    recv: float
    conns: float
    dns: float


# MACs com prefixo 02: (administrados localmente) — claramente fictícios.
KNOWN_PROFILES = [
    DeviceProfile("02:00:00:00:00:01", "notebook-trabalho", "192.168.0.10", "Notebook", "work", 0.35, 8e6, 60e6, 180, 120),
    DeviceProfile("02:00:00:00:00:02", "pc-desktop", "192.168.0.11", "Desktop", "work", 0.8, 10e6, 90e6, 200, 120),
    DeviceProfile("02:00:00:00:00:03", "smartphone-ana", "192.168.0.20", "Smartphone", "phone", 1.1, 4e6, 30e6, 120, 90),
    DeviceProfile("02:00:00:00:00:04", "smartphone-pedro", "192.168.0.21", "Smartphone", "phone", 1.1, 3e6, 25e6, 100, 80),
    DeviceProfile("02:00:00:00:00:05", "smart-tv-sala", "192.168.0.30", "Smart TV", "evening", 1.5, 1e6, 400e6, 40, 25),
    DeviceProfile("02:00:00:00:00:06", "console-jogos", "192.168.0.31", "Console", "evening", 1.4, 5e6, 150e6, 90, 40),
    DeviceProfile("02:00:00:00:00:07", "camera-quintal", "192.168.0.40", "Câmera IP", "always", 1.0, 40e6, 2e6, 20, 6),
]
ROGUE_PROFILE = DeviceProfile("02:DE:AD:BE:EF:99", "dispositivo-desconhecido", "192.168.0.87",
                              "Desconhecido", "phone", 1.0, 4e6, 20e6, 60, 70)

SCENARIO_DESCRIPTIONS = {
    "exfiltracao": "Exfiltração (câmera IP)",
    "dns_burst": "Rajada de DNS (desktop)",
    "streaming_incomum": "Streaming incomum (TV)",
    "dispositivo_novo": "Dispositivo intruso",
}
SCENARIO_EFFECTS = {   # cenário -> (hostname afetado, {métrica: multiplicador})
    "exfiltracao": ("camera-quintal", {"bytes_sent": 15, "connections": 2.5}),
    "dns_burst": ("pc-desktop", {"dns_queries": 15, "connections": 3}),
    "streaming_incomum": ("smart-tv-sala", {"bytes_recv": 1.8}),
}
# (cenário, hora de início no ÚLTIMO dia do histórico, nº de intervalos)
HISTORY_SCHEDULE = [("dns_burst", 10.0, 8), ("exfiltracao", 14.0, 6),
                    ("dispositivo_novo", 17.0, 20), ("streaming_incomum", 20.5, 4)]


def _bump(hour, center, width):
    d = np.abs(hour - center)
    d = np.minimum(d, 24 - d)
    return np.exp(-0.5 * (d / width) ** 2)


def activity(pattern: str, hour: float) -> float:
    """Nível de atividade (0..1) de um perfil numa hora do dia."""
    if pattern == "work":
        return 0.08 + 0.92 * np.clip(_bump(hour, 10.5, 2.5) + _bump(hour, 15.5, 2.5), 0, 1)
    if pattern == "evening":
        return 0.08 + 0.92 * _bump(hour, 21, 2.5)
    if pattern == "phone":
        return 0.15 + 0.85 * np.clip(_bump(hour, 8, 1.5) + _bump(hour, 13, 2) + _bump(hour, 21.5, 2.5), 0, 1)
    return 0.75 + 0.25 * _bump(hour, 14, 5)


@register_collector("simulated")
class SimulatedCollector:
    def __init__(self, seed: int | None = None, noise: float = 0.18):
        self.rng = np.random.default_rng(seed)
        self.noise = noise

    def collect(self, ts: datetime, scenarios=(), **_) -> list[Sample]:
        scenarios = set(scenarios)
        profiles = list(KNOWN_PROFILES) + ([ROGUE_PROFILE] if "dispositivo_novo" in scenarios else [])
        hour, weekend = ts.hour + ts.minute / 60, ts.weekday() >= 5
        out = []
        for p in profiles:
            level = float(activity(p.pattern, hour)) * (p.weekend_factor if weekend else 1.0)
            factors = dict.fromkeys(METRICS, 1.0)
            for name, (host, effect) in SCENARIO_EFFECTS.items():
                if name in scenarios and p.hostname == host:
                    for metric, f in effect.items():
                        factors[metric] *= f
            if p is ROGUE_PROFILE and self.rng.random() < 0.4:      # rajadas de upload
                factors["bytes_sent"] *= 12
            peaks = dict(zip(METRICS, (p.sent, p.recv, p.conns, p.dns)))
            vals = {m: max(0, int(round(peaks[m] * level * factors[m] * self.rng.lognormal(0, self.noise))))
                    for m in METRICS}
            out.append(Sample(ts, p.mac, p.hostname, p.ip, p.device_type, **vals))
        return out
