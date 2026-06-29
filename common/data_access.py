"""
data_access.py
--------------
Thin Streamlit + DuckDB wrapper: connection caching and table loading ONLY.
All scoring/risk logic lives in risk_views.py, which has no Streamlit or
DuckDB dependency -- that separation is deliberate (see architecture doc).
"""

from __future__ import annotations
from pathlib import Path

import duckdb
import streamlit as st

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "tprm.duckdb"

TABLES = ["vendors", "assessments", "domain_scores", "evidence", "findings", "kris"]


@st.cache_resource
def get_connection():
    if not DB_PATH.exists():
        st.error(
            f"Database not found at `{DB_PATH}`.\n\n"
            "Run `python scripts/generate_synthetic_data.py` from the project root first, "
            "then refresh this page."
        )
        st.stop()
    return duckdb.connect(str(DB_PATH), read_only=True)


@st.cache_data(ttl=300)
def load_tables() -> dict:
    con = get_connection()
    return {name: con.execute(f"SELECT * FROM {name}").df() for name in TABLES}
