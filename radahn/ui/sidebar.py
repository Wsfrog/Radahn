import streamlit as st

from ..container import Container
from ..infrastructure.collectors.simulated import SCENARIO_DESCRIPTIONS
from .components import md


def render(c: Container) -> int:
    """Desenha a sidebar, executa as ações de simulação e devolve a janela (horas)."""
    with st.sidebar:
        md('<div class="brand">Radahn</div><div class="brand-sub">Monitor de rede doméstica</div>')
        window = st.slider("Janela de análise", 6, 72, 24, step=6, format="%d h")
        with st.expander("Simulação"):
            scenarios = st.multiselect("Cenários", list(SCENARIO_DESCRIPTIONS), format_func=SCENARIO_DESCRIPTIONS.get,
                                       placeholder="Nenhum")
            n = st.slider(f"Avançar (intervalos de {c.settings.interval_minutes} min)", 1, 16, 4)
            if st.button("Avançar", type="primary", use_container_width=True):
                c.demo.advance(n, scenarios)
            if st.button("Regenerar dados", use_container_width=True):
                c.demo.seed()
        md('<div class="fine" style="margin-top:24px">Dados fictícios. Use somente em redes que você '
           'administra ou tem autorização para monitorar.</div>')
    return window
