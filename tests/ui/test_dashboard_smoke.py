from pathlib import Path

import pytest

pytest.importorskip("streamlit")
pytest.importorskip("plotly")
from streamlit.testing.v1 import AppTest  # noqa: E402


def test_dashboard_runs_and_reacts(tmp_path, monkeypatch):
    import streamlit as st
    monkeypatch.setenv("RADAHN_DB_PATH", str(tmp_path / "ui.db"))
    monkeypatch.setenv("RADAHN_LOG_LEVEL", "WARNING")
    st.cache_resource.clear()
    st.cache_data.clear()
    at = AppTest.from_file(str(Path(__file__).resolve().parents[2] / "app.py"), default_timeout=120).run()
    assert not at.exception
    assert len(at.tabs) == 5
    [b for b in at.button if b.label == "Avançar"][0].click().run()   # sidebar
    assert not at.exception
    auth = [b for b in at.button if b.label == "Autorizar"]
    assert auth, "deveria haver um dispositivo desconhecido para autorizar"
    auth[0].click().run()
    assert not at.exception
