"""Utilitários de UI que dependem do Streamlit."""
from __future__ import annotations

from dataclasses import dataclass

import streamlit as st

from ..container import Container
from ..domain.models import AnalysisResult
from .theme import CSS


@dataclass
class TabContext:
    container: Container
    result: AnalysisResult
    window_hours: int


def apply_theme() -> None:
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


def md(html: str) -> None:
    st.markdown(html, unsafe_allow_html=True)


def show(fig) -> None:
    """Plotly na largura total, sem barra de ferramentas."""
    cfg = {"displayModeBar": False}
    try:
        st.plotly_chart(fig, width="stretch", config=cfg)
    except TypeError:
        st.plotly_chart(fig, use_container_width=True, config=cfg)
