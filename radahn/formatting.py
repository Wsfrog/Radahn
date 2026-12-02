"""Formatação de valores (bytes/contagens) compartilhada por regras e UI."""
from __future__ import annotations

import math

from .domain.models import METRIC_LABELS


def fmt_bytes(n) -> str:
    if n is None or (isinstance(n, float) and math.isnan(n)):
        return "—"
    n = float(n)
    for unit in ("B", "KB", "MB", "GB"):
        if abs(n) < 1000:
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1000
    return f"{n:.1f} TB"


def fmt_value(metric: str, value) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "—"
    return fmt_bytes(value) if metric.startswith("bytes") else f"{value:,.0f}".replace(",", ".")


def metric_label(metric: str) -> str:
    return METRIC_LABELS.get(metric, metric)
