"""
screens/concentration_risk.py — Concentration & Emerging Risk
"""
import sys
from pathlib import Path

import streamlit as st
import plotly.graph_objects as go

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from common.data_access import load_tables  # noqa: E402
from common.risk_views import vendor_overall_risk_table, display_table  # noqa: E402
from common.chart_theme import CATEGORICAL_PALETTE, themed_layout  # noqa: E402
from common.i18n import tr, translate_country, translate_risk_label  # noqa: E402

st.title(tr("concentration_title"))


def _labeled_bar_chart(series, y_title):
    """Bar chart with a distinct color per bar and the $ value + % of total printed above it --
    no separate legend needed since each bar is already labeled on the x-axis and annotated directly."""
    total = series.sum()
    colors = [CATEGORICAL_PALETTE[i % len(CATEGORICAL_PALETTE)] for i in range(len(series))]
    text_labels = [f"${v:,.0f}<br>{100 * v / total:.1f}%" if total else f"${v:,.0f}" for v in series.values]
    fig = go.Figure(go.Bar(x=series.index, y=series.values, marker_color=colors, text=text_labels, textposition="outside"))
    fig.update_layout(**themed_layout(
        height=380,
        yaxis_title=y_title,
        margin=dict(t=40, b=20, l=20, r=20),
        showlegend=False,
        yaxis_range=[0, series.max() * 1.25 if len(series) else 1],
    ))
    return fig


tables = load_tables()
risk_df = vendor_overall_risk_table(tables["vendors"], tables["assessments"], tables["domain_scores"])
active = risk_df[risk_df["status"] == "Active"]
tier1 = active[active["tier"] == "Tier 1"]

with st.container(border=True):
    st.subheader(tr("by_country_subheader"), help=tr("by_country_caption"))
    by_country = tier1.groupby("country_of_operation")["annual_spend_cad"].sum().sort_values(ascending=False)
    if by_country.empty:
        st.caption(tr("no_tier1_to_chart"))
    else:
        top_country_translated = translate_country(by_country.index[0])
        top_pct = 100 * by_country.iloc[0] / by_country.sum()
        by_country_display = by_country.copy()
        by_country_display.index = by_country_display.index.map(translate_country)
        st.plotly_chart(_labeled_bar_chart(by_country_display, tr("yaxis_spend")), use_container_width=True)
        st.caption(tr("top_country_caption").format(country=top_country_translated, pct=f"{top_pct:.1f}"))

st.divider()

with st.container(border=True):
    st.subheader(tr("by_category_subheader"), help=tr("by_country_caption"))
    by_cat = tier1.groupby("service_category")["annual_spend_cad"].sum().sort_values(ascending=False)
    if by_cat.empty:
        st.caption(tr("no_tier1_to_chart"))
    else:
        st.plotly_chart(_labeled_bar_chart(by_cat, tr("yaxis_spend")), use_container_width=True)

st.divider()

with st.container(border=True):
    st.subheader(tr("escalated_subheader"), help=tr("escalated_caption"))
    escalated = active[active["escalated"] == True]  # noqa: E712
    if escalated.empty:
        st.success(tr("escalated_empty"))
    else:
        col_vendor, col_category = tr("col_vendor"), tr("col_category")
        col_country, col_residual = tr("col_country"), tr("col_residual")

        edisp = escalated[["vendor_id", "vendor_name", "service_category", "country_of_operation", "overall_label"]].copy()
        edisp["country_of_operation"] = edisp["country_of_operation"].apply(translate_country)
        edisp["overall_label"] = edisp["overall_label"].apply(translate_risk_label)
        edisp = edisp.rename(columns={
            "vendor_name": col_vendor, "service_category": col_category,
            "country_of_operation": col_country, "overall_label": col_residual,
        })
        edisp = edisp.reset_index(drop=True)

        st.caption(tr("click_row_hint"))
        event = st.dataframe(
            edisp,
            column_order=[col_vendor, col_category, col_country, col_residual],
            hide_index=True,
            use_container_width=True,
            height=38 + 35 * len(edisp),
            on_select="rerun",
            selection_mode="single-row",
            key="concentration_escalated_select",
        )
        if event.selection.rows:
            selected_vendor_id = edisp.iloc[event.selection.rows[0]]["vendor_id"]
            st.session_state["selected_vendor_id"] = selected_vendor_id
            st.switch_page("screens/vendor_profile.py")
