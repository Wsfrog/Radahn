import streamlit as st

from ...domain.models import STATUS_LEARNING, STATUS_UNKNOWN
from ...formatting import fmt_bytes, fmt_value
from .. import widgets as w
from ..components import TabContext, md


def render(ctx: TabContext) -> None:
    devs = ctx.result.devices.sort_values(["sev_rank", "hostname"], ascending=[False, True])
    rows, flags = [], []
    for d in devs.itertuples():
        if d.status == STATUS_UNKNOWN:
            st_cell = w.status(w.tone_of(d.sev_rank), "Desconhecido")
        elif d.status == STATUS_LEARNING:
            st_cell = w.status("gray", "Em aprendizado")
        else:
            st_cell = w.status(w.tone_of(d.sev_rank), ("Normal", "Atenção", "Crítico")[d.sev_rank])
        rows.append([w.two_line(d.hostname, f"{d.device_type} · {d.mac}"), st_cell, d.ip,
                     fmt_bytes(d.bytes_sent), fmt_bytes(d.bytes_recv),
                     fmt_value("connections", d.connections), fmt_value("dns_queries", d.dns_queries),
                     f"{d.last_seen:%d/%m %H:%M}"])
        flags.append(d.status == STATUS_UNKNOWN)
    md(w.table(["Dispositivo", "Status", "IP", "Enviado", "Recebido", "Conexões", "DNS", "Visto por último"],
               rows, num_cols=(3, 4, 5, 6), flags=flags))

    unk = ctx.result.devices[ctx.result.devices["status"] == STATUS_UNKNOWN]
    if unk.empty:
        return
    md(w.note(f"<b>{w.plural(len(unk), 'dispositivo não reconhecido', 'dispositivos não reconhecidos')}.</b> "
              "Se for seu, autorize para o modelo aprendê-lo (leva cerca de 2 dias de dados). "
              "Se não, investigue no roteador: troque a senha do Wi-Fi ou bloqueie o MAC."))
    names = ctx.result.names
    c1, c2 = st.columns([3, 1], gap="small", vertical_alignment="bottom")
    mac = c1.selectbox("Dispositivo", unk["mac"], format_func=lambda m: f"{names[m]} · {m}",
                       label_visibility="collapsed")
    if c2.button("Autorizar", type="primary", use_container_width=True):
        ctx.container.device_service.authorize(mac)
        st.rerun()
