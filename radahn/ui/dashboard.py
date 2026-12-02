"""Orquestra o dashboard: sidebar -> análise (com cache) -> cabeçalho -> abas.
Sem regra de negócio aqui."""
import streamlit as st

from ..container import Container, build_container
from ..domain.models import STATUS_UNKNOWN, Severity
from ..formatting import fmt_bytes
from ..settings import BASE_DIR
from . import sidebar
from . import widgets as w
from .components import TabContext, apply_theme, md
from .tabs import about, alerts, devices, model, overview


@st.cache_resource
def get_container() -> Container:
    return build_container()


@st.cache_data(show_spinner=False)
def cached_analysis(_container: Container, data_version: str, window_hours: int):
    """`data_version` é a chave de cache: só recalcula quando os dados mudam."""
    return _container.detection.analyze(window_hours)


def _summary(n_crit: int, n_att: int, n_unknown: int):
    parts = []
    if n_crit:
        parts.append(w.plural(n_crit, "incidente crítico", "incidentes críticos"))
    if n_att:
        parts.append(w.plural(n_att, "de atenção", "de atenção"))
    if n_unknown:
        parts.append(w.plural(n_unknown, "dispositivo desconhecido", "dispositivos desconhecidos"))
    if n_crit:
        return "red", "Ação necessária", " · ".join(parts)
    if parts:
        return "orange", "Requer atenção", " · ".join(parts)
    return "green", "Tudo normal", "Nenhum comportamento fora do padrão na janela."


def render() -> None:
    st.set_page_config(page_title="Radahn", page_icon=str(BASE_DIR / "assets" / "icon.png"), layout="wide")
    apply_theme()
    c = get_container()
    if c.traffic.latest_ts() is None:
        c.demo.seed()                                   # 1ª execução: dados simulados

    window = sidebar.render(c)
    res = cached_analysis(c, c.db.data_version(), window)
    devs, inc = res.devices, res.incidents
    n_unknown = int((devs["status"] == STATUS_UNKNOWN).sum())
    n_crit = int((inc["sev_rank"] == Severity.CRITICAL).sum())
    n_att = int((inc["sev_rank"] == Severity.ATTENTION).sum())

    md(w.hero("Radahn", "Monitor de rede doméstica"))
    tone, title, subtitle = _summary(n_crit, n_att, n_unknown)
    md(w.status_card(tone, title, subtitle, f"{res.window_start:%d/%m %H:%M} – {res.window_end:%d/%m %H:%M}"))
    md(w.kpis([
        ("Dispositivos", len(devs), None),
        ("Desconhecidos", n_unknown, "red" if n_unknown else None),
        ("Críticos", n_crit, "red" if n_crit else None),
        ("Atenção", n_att, "orange" if n_att else None),
        ("Tráfego na janela", fmt_bytes(devs["bytes_sent"].sum() + devs["bytes_recv"].sum()), None)]))

    ctx = TabContext(c, res, window)
    tabs = st.tabs(["Visão geral", "Dispositivos", "Modelo", "Alertas", "Sobre"])
    for tab, module in zip(tabs, (overview, devices, model, alerts, about)):
        with tab:
            module.render(ctx)

    md(f'<div class="fine" style="margin-top:2.5rem">Baseline treinado com {res.train_points:,} amostras · '
       f'análise em {res.elapsed_s:.2f} s · uso restrito a redes autorizadas</div>'.replace(",", "."))
