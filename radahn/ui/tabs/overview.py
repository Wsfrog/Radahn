import streamlit as st

from ...domain.models import METRICS
from ...formatting import metric_label
from .. import charts
from .. import widgets as w
from ..components import TabContext, md, show


def render(ctx: TabContext) -> None:
    r = ctx.result
    metric = st.segmented_control("Métrica", METRICS, default=METRICS[0], format_func=metric_label,
                                  key="metric_overview", label_visibility="collapsed") or METRICS[0]
    md(w.section("Tráfego da rede", f"{metric_label(metric)} · real × esperado · {charts.unit_label(metric)}"))
    show(charts.network_chart(r.scores, metric))
    left, right = st.columns([3, 2], gap="medium")
    with left:
        md(w.section("Severidade no tempo", "Cada linha é um dispositivo"))
        show(charts.severity_heatmap(r.timeline, r.names))
    with right:
        md(w.section("Volume por dispositivo", "GB na janela"))
        show(charts.top_talkers_chart(r.devices))
