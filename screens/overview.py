"""
screens/overview.py — Portfolio Overview
"""
import sys
from pathlib import Path

import streamlit as st
import plotly.graph_objects as go

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from common.data_access import load_tables  # noqa: E402
from common.risk_views import vendor_overall_risk_table, display_table  # noqa: E402
from common.chart_theme import RISK_LABEL_ORDER, RISK_LABEL_COLORS, themed_layout  # noqa: E402
from common.i18n import tr, translate_risk_label  # noqa: E402

st.title(tr("overview_title"))

tables = load_tables()
risk_df = vendor_overall_risk_table(tables["vendors"], tables["assessments"], tables["domain_scores"])
active = risk_df[risk_df["status"] == "Active"]

as_of = tables["kris"]["measurement_date"].max()
st.caption(f"{tr('as_of_label')} {as_of}")

with st.container(border=True):
    col1, col2, col3, col4 = st.columns(4)
    col1.metric(tr("metric_active_vendors"), len(active))
    col2.metric(tr("metric_tier1"), int((active["tier"] == "Tier 1").sum()))
    col3.metric(tr("metric_high_critical"), int(active["overall_score"].fillna(0).ge(4).sum()))
    col4.metric(tr("metric_escalated"), int(active["escalated"].fillna(False).sum()))

st.divider()

with st.container(border=True):
    st.subheader(tr("distribution_subheader"))
    counts = active["overall_label"].value_counts().reindex(RISK_LABEL_ORDER).fillna(0)
    fig = go.Figure(go.Bar(
        x=[translate_risk_label(label) for label in RISK_LABEL_ORDER],
        y=counts.values,
        marker_color=[RISK_LABEL_COLORS[label] for label in RISK_LABEL_ORDER],
    ))
    fig.update_layout(**themed_layout(height=340, margin=dict(t=20, b=20, l=20, r=20), yaxis_title=tr("yaxis_vendors")))
    st.plotly_chart(fig, use_container_width=True)

st.divider()

with st.container(border=True):
    st.subheader(tr("watchlist_subheader"))
    watch = active[active["overall_score"].fillna(0) >= 4].sort_values("overall_score", ascending=False)
    if watch.empty:
        st.success(tr("watchlist_empty"))
    else:
        col_vendor, col_category = tr("col_vendor"), tr("col_category")
        col_residual, col_escalated = tr("col_residual"), tr("col_escalated")

        wdisp = watch[["vendor_id", "vendor_name", "service_category", "overall_label", "escalated"]].copy()
        wdisp["overall_label"] = wdisp["overall_label"].apply(translate_risk_label)
        wdisp["escalated"] = wdisp["escalated"].map({True: tr("yes"), False: tr("no")})
        wdisp = wdisp.rename(columns={
            "vendor_name": col_vendor, "service_category": col_category,
            "overall_label": col_residual, "escalated": col_escalated,
        })
        wdisp = wdisp.reset_index(drop=True)

        st.caption(tr("click_row_hint"))
        event = st.dataframe(
            wdisp,
            column_order=[col_vendor, col_category, col_residual, col_escalated],
            hide_index=True,
            use_container_width=True,
            height=38 + 35 * len(wdisp),
            on_select="rerun",
            selection_mode="single-row",
            key="overview_watchlist_select",
        )
        if event.selection.rows:
            selected_vendor_id = wdisp.iloc[event.selection.rows[0]]["vendor_id"]
            st.session_state["selected_vendor_id"] = selected_vendor_id
            st.switch_page("screens/vendor_profile.py")

st.caption(tr("overview_footer_caption"))
