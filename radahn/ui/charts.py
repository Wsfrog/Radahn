"""Gráficos Plotly no estilo do tema: fundo transparente, grade quase invisível,
paleta discreta e cor só onde há informação (alertas)."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from ..domain.models import Severity
from .theme import BLUE, FAINT, FONT, GRID, MUTED, ORANGE, RED, TEXT

SEV_COLOR = {Severity.ATTENTION: ORANGE, Severity.CRITICAL: RED}


def unit_label(metric: str) -> str:
    return "MB por intervalo" if metric.startswith("bytes") else "contagem por intervalo"


def _scale(metric: str) -> float:
    return 1e6 if metric.startswith("bytes") else 1.0


def _base(fig: go.Figure, height: int = 340, legend: bool = True) -> go.Figure:
    fig.update_layout(
        height=height, margin=dict(l=8, r=8, t=30 if legend else 10, b=8),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, size=12, color=MUTED), hovermode="x unified", showlegend=legend,
        legend=dict(orientation="h", x=0, y=1.14, bgcolor="rgba(0,0,0,0)", font=dict(size=12)),
        hoverlabel=dict(bgcolor="white", bordercolor="rgba(0,0,0,0.12)", font=dict(family=FONT, color=TEXT, size=12)))
    fig.update_xaxes(showgrid=False, showline=False, zeroline=False, ticks="", tickfont=dict(color=FAINT))
    fig.update_yaxes(gridcolor=GRID, showline=False, zeroline=False, ticks="", tickfont=dict(color=FAINT))
    return fig


def _alert_markers(fig, d, scale):
    for sev, color in SEV_COLOR.items():
        pts = d[d["sev_rank"] == sev]
        if not pts.empty:
            fig.add_trace(go.Scatter(x=pts["ts"], y=pts["actual"] / scale, mode="markers", name=sev.label,
                                     marker=dict(size=8, color=color, line=dict(width=1.5, color="white"))))


def _expected_and_actual(fig, ts, expected, actual, scale):
    fig.add_trace(go.Scatter(x=ts, y=expected / scale, name="Esperado",
                             line=dict(color="#8E8E93", width=1.4, dash="dot")))
    fig.add_trace(go.Scatter(x=ts, y=actual / scale, name="Real", line=dict(color=TEXT, width=1.8)))


def network_chart(scores: pd.DataFrame, metric: str) -> go.Figure:
    scale = _scale(metric)
    tot = (scores[scores["metric"] == metric].groupby("ts")
           .agg(actual=("actual", "sum"), expected=("expected", "sum"), sev_rank=("sev_rank", "max")).reset_index())
    fig = go.Figure()
    _expected_and_actual(fig, tot["ts"], tot["expected"], tot["actual"], scale)
    _alert_markers(fig, tot, scale)
    return _base(fig)


def device_chart(d: pd.DataFrame, metric: str) -> go.Figure:
    scale = _scale(metric)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=d["ts"], y=d["upper_att"] / scale, line=dict(width=0), showlegend=False,
                             hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=d["ts"], y=d["expected"] / scale, name="Faixa normal", fill="tonexty",
                             fillcolor="rgba(0,113,227,0.10)", line=dict(width=0)))
    _expected_and_actual(fig, d["ts"], d["expected"], d["actual"], scale)
    _alert_markers(fig, d, scale)
    return _base(fig)


def zscore_chart(d: pd.DataFrame, z_attention: float, z_critical: float) -> go.Figure:
    fig = go.Figure(go.Scatter(x=d["ts"], y=d["z"], name="z-score", line=dict(color=BLUE, width=1.6)))
    fig.add_hline(y=z_attention, line_dash="dot", line_color=ORANGE, line_width=1)
    fig.add_hline(y=z_critical, line_dash="dot", line_color=RED, line_width=1)
    return _base(fig, height=220, legend=False)


def severity_heatmap(timeline: pd.DataFrame, names: dict) -> go.Figure:
    mat = timeline.pivot_table(index="mac", columns="ts", values="sev_rank", aggfunc="max")
    fig = go.Figure(go.Heatmap(
        z=mat.values, x=mat.columns, y=[names.get(m, m) for m in mat.index], zmin=0, zmax=2,
        colorscale=[[0, "#EDEDF0"], [0.5, ORANGE], [1, RED]], showscale=False, xgap=2, ygap=4,
        hovertemplate="%{y}<br>%{x|%d/%m %H:%M}<extra></extra>"))
    fig.update_layout(hovermode="closest")
    fig = _base(fig, height=320, legend=False)
    fig.update_layout(hovermode="closest")
    fig.update_yaxes(showgrid=False, autorange="reversed")
    return fig


def top_talkers_chart(devs: pd.DataFrame) -> go.Figure:
    d = devs.sort_values("bytes_recv")
    fig = go.Figure()
    fig.add_trace(go.Bar(y=d["hostname"], x=d["bytes_recv"] / 1e9, name="Recebido", orientation="h",
                         marker=dict(color=BLUE, cornerradius=4)))
    fig.add_trace(go.Bar(y=d["hostname"], x=d["bytes_sent"] / 1e9, name="Enviado", orientation="h",
                         marker=dict(color="#9CC9F5", cornerradius=4)))
    fig.update_layout(barmode="group", bargap=0.35, hovermode="closest")
    fig = _base(fig, height=320)
    fig.update_layout(hovermode="closest")
    fig.update_yaxes(showgrid=False)
    fig.update_xaxes(showgrid=True, gridcolor=GRID)
    return fig
