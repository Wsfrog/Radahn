"""Configuração tipada e imutável. Nada de constantes globais espalhadas:
quem precisa de um limiar recebe um `DetectionSettings`. Dá para sobrescrever por
variáveis de ambiente (RADAHN_*) sem mexer no código."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping

BASE_DIR = Path(__file__).resolve().parent.parent


def _min_abs_delta() -> dict:
    # Diferença absoluta mínima (real - previsto) para valer um alerta (filtra ruído em volume baixo).
    return {"bytes_sent": 2_000_000, "bytes_recv": 5_000_000, "connections": 20, "dns_queries": 30}


def _unknown_critical() -> dict:
    # Dispositivo desconhecido não tem baseline: limites fixos por intervalo para virar Crítico.
    return {"bytes_sent": 20_000_000, "bytes_recv": 300_000_000, "connections": 500, "dns_queries": 400}


@dataclass(frozen=True)
class DetectionSettings:
    model: str = "linear"            # chave no registry de modelos (ml/__init__.py)
    z_attention: float = 3.0
    z_critical: float = 5.0
    min_sigma: float = 0.10          # piso do desvio dos resíduos (escala log)
    n_harmonics: int = 4             # harmônicos seno/cosseno do ciclo de 24h
    min_train_points: int = 192      # 2 dias com intervalos de 15 min
    train_lookback_days: int = 14    # só lê do banco o histórico necessário (escala!)
    min_abs_delta: Mapping[str, float] = field(default_factory=_min_abs_delta)
    unknown_critical: Mapping[str, float] = field(default_factory=_unknown_critical)


@dataclass(frozen=True)
class Settings:
    db_path: Path = BASE_DIR / "data" / "radahn.db"
    interval_minutes: int = 15
    retention_days: int = 90
    collector: str = "simulated"     # chave no registry de coletores
    log_level: str = "INFO"
    detection: DetectionSettings = field(default_factory=DetectionSettings)

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> "Settings":
        env = os.environ if env is None else env
        det = DetectionSettings(
            model=env.get("RADAHN_MODEL", "linear"),
            z_attention=float(env.get("RADAHN_Z_ATTENTION", 3.0)),
            z_critical=float(env.get("RADAHN_Z_CRITICAL", 5.0)),
            train_lookback_days=int(env.get("RADAHN_LOOKBACK_DAYS", 14)),
        )
        return cls(
            db_path=Path(env.get("RADAHN_DB_PATH", cls.db_path)),
            retention_days=int(env.get("RADAHN_RETENTION_DAYS", 90)),
            collector=env.get("RADAHN_COLLECTOR", "simulated"),
            log_level=env.get("RADAHN_LOG_LEVEL", "INFO"),
            detection=det,
        )
