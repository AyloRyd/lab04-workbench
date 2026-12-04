"""Демонстраційний режим без ключа і мережі: PYTHONPATH=. uv run streamlit run tests/demo_app.py"""

import runpy
import tempfile
from pathlib import Path

import streamlit as st

from tests.helpers import build_test_service

if "service" not in st.session_state:
    st.session_state["service"], _ = build_test_service(Path(tempfile.mkdtemp()))
st.sidebar.warning("Демонстраційний режим: підмінні моделі і тестове сховище, без Gemini.")
runpy.run_path(str(Path(__file__).resolve().parent.parent / "streamlit_app.py"), run_name="__main__")
