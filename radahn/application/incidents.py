"""Agrupa eventos consecutivos (mesmo dispositivo+métrica) em incidentes."""
from __future__ import annotations

import pandas as pd

INCIDENT_COLUMNS = ["mac", "metric", "inicio", "fim", "intervalos", "sev_rank", "pico_z", "pico_real"]


def group_incidents(events: pd.DataFrame, interval_minutes: int) -> pd.DataFrame:
    if events.empty:
        return pd.DataFrame(columns=INCIDENT_COLUMNS)
    ev = events.sort_values(["mac", "metric", "ts"]).copy()
    new_run = ev.groupby(["mac", "metric"])["ts"].diff() > pd.Timedelta(minutes=interval_minutes * 1.5)
    ev["grp"] = new_run.groupby([ev["mac"], ev["metric"]]).cumsum()
    agg = (ev.groupby(["mac", "metric", "grp"])
             .agg(inicio=("ts", "min"), fim=("ts", "max"), intervalos=("ts", "count"),
                  sev_rank=("sev_rank", "max"), pico_z=("z_score", "max"), pico_real=("actual", "max"))
             .reset_index()
             .sort_values(["sev_rank", "inicio"], ascending=[False, False]))
    return agg[INCIDENT_COLUMNS].reset_index(drop=True)
