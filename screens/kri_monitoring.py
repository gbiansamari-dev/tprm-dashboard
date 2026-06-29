"""
screens/kri_monitoring.py — KRI Monitoring
"""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st
import plotly.graph_objects as go

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from common.data_access import load_tables  # noqa: E402
from common.risk_views import vendor_overall_risk_table  # noqa: E402
from common.chart_theme import STATUS_COLORS, STATUS_BADGE_COLOR, NAVY, themed_layout  # noqa: E402
from common.i18n import tr, translate_status, translate_kri_name, translate_country  # noqa: E402

st.title(tr("kri_title"))

tables = load_tables()
kris = tables["kris"]

PERCENT_KRIS = ["pct_tier1_overdue", "pct_expired_evidence", "max_concentration_pct", "pct_overdue_findings"]

st.subheader(tr("kri_threshold_subheader"), help=tr("kri_threshold_help"))

for kri_key in PERCENT_KRIS:
    sub = kris[kris["kri_key"] == kri_key].sort_values("measurement_date")
    if sub.empty:
        continue
    latest = sub.iloc[-1]
    color = STATUS_COLORS.get(latest["status"], "#888888")
    badge_color = STATUS_BADGE_COLOR.get(latest["status"], "gray")

    label = translate_kri_name(kri_key, latest["kri_name"])
    if kri_key == "max_concentration_pct" and pd.notna(latest.get("context")):
        label = f"{label} — {tr('kri_concentration_currently')} {translate_country(latest['context'])}"

    with st.container(border=True):
        c1, c2 = st.columns([1, 2])
        with c1:
            st.markdown(f"**{label}**")
            st.markdown(
                f"<span style='font-size:2.2rem; color:{color}'>{latest['value']}%</span>",
                unsafe_allow_html=True,
            )
            st.badge(translate_status(latest["status"]), color=badge_color)
            threshold_bits = []
            if pd.notna(latest["threshold_amber"]):
                threshold_bits.append(f"{tr('kri_amber_if')} {latest['threshold_amber']}%")
            if pd.notna(latest["threshold_red"]):
                threshold_bits.append(f"{tr('kri_red_if')} {latest['threshold_red']}%")
            if threshold_bits:
                st.caption(" · ".join(threshold_bits))
        with c2:
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=sub["measurement_date"], y=sub["value"], mode="lines+markers", name="Actual value",
                line=dict(color=NAVY),
            ))
            if pd.notna(latest["threshold_amber"]):
                fig.add_hline(
                    y=latest["threshold_amber"], line_dash="dot", line_color=STATUS_COLORS["Amber"],
                    annotation_text=tr("kri_amber_annotation"), annotation_position="top left",
                    annotation_font_color=STATUS_COLORS["Amber"],
                )
            if pd.notna(latest["threshold_red"]):
                fig.add_hline(
                    y=latest["threshold_red"], line_dash="dot", line_color=STATUS_COLORS["Red"],
                    annotation_text=tr("kri_red_annotation"), annotation_position="top left",
                    annotation_font_color=STATUS_COLORS["Red"],
                )
            fig.update_layout(**themed_layout(height=240, margin=dict(t=30, b=10, l=10, r=10), yaxis_title=tr("yaxis_pct")))
            st.plotly_chart(fig, use_container_width=True)

st.divider()
st.subheader(tr("kri_momentum_subheader"))
st.caption(tr("kri_momentum_caption"))

count_sub = kris[kris["kri_key"] == "high_critical_vendor_count"].sort_values("measurement_date")
if not count_sub.empty:
    latest_count = count_sub.iloc[-1]["value"]
    prev_count = count_sub.iloc[-2]["value"] if len(count_sub) >= 2 else latest_count
    delta = latest_count - prev_count

    risk_df = vendor_overall_risk_table(tables["vendors"], tables["assessments"], tables["domain_scores"])
    any_critical = (risk_df["overall_score"].fillna(0) >= 5).any()

    if delta > 5 or any_critical:
        momentum_status = "Red"
    elif delta > 2:
        momentum_status = "Amber"
    else:
        momentum_status = "Green"

    with st.container(border=True):
        c1, c2 = st.columns([1, 2])
        with c1:
            st.metric(
                tr("kri_metric_label"),
                int(latest_count),
                delta=int(delta),
                delta_color="inverse",  # an increase is the bad direction here
            )
            st.badge(translate_status(momentum_status), color=STATUS_BADGE_COLOR.get(momentum_status, "gray"))
            if any_critical:
                st.caption(tr("kri_critical_note"))
        with c2:
            fig2 = go.Figure(go.Bar(x=count_sub["measurement_date"], y=count_sub["value"], marker_color=NAVY))
            fig2.update_layout(**themed_layout(height=240, margin=dict(t=10, b=10, l=10, r=10), yaxis_title=tr("yaxis_vendor_count")))
            st.plotly_chart(fig2, use_container_width=True)
