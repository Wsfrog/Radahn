import streamlit as st

from ...domain.models import METRICS
from ...formatting import metric_label
from .. import charts
from .. import widgets as w
from ..components import TabContext, md, show


def render(ctx: TabContext) -> None:
    r, det = ctx.result, ctx.container.settings.detection
    macs = r.scores["mac"].unique() if not r.scores.empty else []
    if len(macs) == 0:
        md(w.note("Nenhum dispositivo com baseline ainda."))
        return
    c1, c2 = st.columns(2, gap="medium")
    mac = c1.selectbox("Dispositivo", macs, format_func=lambda m: r.names[m])
    metric = c2.selectbox("Métrica", METRICS, format_func=metric_label, key="metric_model")
    d = r.scores[(r.scores["mac"] == mac) & (r.scores["metric"] == metric)]
    md(w.section(r.names[mac], f"{metric_label(metric)} · {charts.unit_label(metric)}"))
    show(charts.device_chart(d, metric))
    md(w.section("Desvio do esperado", f"z-score · Atenção ≥ {det.z_attention:g} · Crítico ≥ {det.z_critical:g}"))
    show(charts.zscore_chart(d, det.z_attention, det.z_critical))
    md(f'<div class="fine">Modelo {w.esc(det.model)} · σ dos resíduos no treino (escala log): '
       f'{d["sigma"].iloc[0]:.2f} · apenas desvios para cima geram alerta.</div>')
