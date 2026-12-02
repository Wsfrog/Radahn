import streamlit as st

from ...domain.models import Severity
from ...formatting import fmt_value, metric_label
from .. import widgets as w
from ..components import TabContext, md


def render(ctx: TabContext) -> None:
    r = ctx.result
    inc = r.incidents
    if inc.empty:
        md(w.note("<b>Sem alertas na janela.</b> Nada fora do padrão."))
        return
    rows = [[w.status(w.tone_of(i.sev_rank), Severity(i.sev_rank).label), i.dispositivo, metric_label(i.metric),
             f"{i.inicio:%d/%m %H:%M}", f"{i.fim:%d/%m %H:%M}",
             "—" if i.metric == "novo_dispositivo" else fmt_value(i.metric, i.pico_real),
             "—" if i.pico_z != i.pico_z else f"{float(i.pico_z):.1f}"] for i in inc.itertuples()]
    md(w.table(["Severidade", "Dispositivo", "Tipo", "Início", "Fim", "Pico", "z"], rows, num_cols=(5, 6)))
    st.download_button("Baixar eventos (CSV)", r.events.to_csv(index=False), "radahn_eventos.csv")
    with st.expander("Eventos individuais"):
        ev = r.events.sort_values("ts", ascending=False).head(200)
        md(w.table(["Horário", "Dispositivo", "Tipo", "Detalhe"],
                   [[f"{e.ts:%d/%m %H:%M}", r.names.get(e.mac, e.mac), metric_label(e.metric), e.message]
                    for e in ev.itertuples()], wrap_cols=(3,)))
