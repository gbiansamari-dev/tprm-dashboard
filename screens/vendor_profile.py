"""
screens/vendor_profile.py — Vendor Risk Profile (drill-down)
"""
import sys
from pathlib import Path

import streamlit as st
import plotly.graph_objects as go

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from common.data_access import load_tables  # noqa: E402
from common.risk_views import (  # noqa: E402
    vendor_tier_table,
    domain_breakdown_for_assessment,
    display_table,
    nowrap,
)
from common.chart_theme import themed_layout, TEAL  # noqa: E402
from common.i18n import (  # noqa: E402
    tr,
    translate_tier,
    translate_risk_label,
    translate_domain,
    translate_vendor_status,
    translate_assessment_status,
    translate_assessment_type,
    translate_evidence_status,
    translate_finding_status,
)

st.title(tr("profile_title"))

tables = load_tables()
vendors = vendor_tier_table(tables["vendors"])
vendor_names_sorted = sorted(vendors["vendor_name"])

# If we arrived here via a click-through from Overview or Concentration Risk,
# pre-select that vendor. Popped (not just read) so it only applies once --
# manually changing the dropdown afterward isn't overridden by it again.
default_index = 0
incoming_id = st.session_state.pop("selected_vendor_id", None)
if incoming_id is not None:
    match = vendors[vendors["vendor_id"] == incoming_id]
    if not match.empty:
        incoming_name = match.iloc[0]["vendor_name"]
        if incoming_name in vendor_names_sorted:
            default_index = vendor_names_sorted.index(incoming_name)

vendor_name = st.selectbox(tr("select_vendor"), vendor_names_sorted, index=default_index)
vendor_row = vendors[vendors["vendor_name"] == vendor_name].iloc[0]
vendor_id = vendor_row["vendor_id"]

with st.container(border=True):
    col1, col2, col3, col4 = st.columns([1, 2, 1.2, 1])
    with col1:
        st.metric(tr("col_tier"), translate_tier(vendor_row["tier"]))
    with col2:
        # Plain text instead of st.metric here on purpose -- metric values truncate
        # long strings with an ellipsis ("Market Data & R..."); this wraps instead.
        st.caption(tr("metric_category"))
        st.markdown(f"#### {vendor_row['service_category']}")
    with col3:
        st.metric(tr("metric_country"), vendor_row["country_of_operation"])
    with col4:
        st.metric(tr("metric_status"), translate_vendor_status(vendor_row["status"]))

st.divider()

assessments = (
    tables["assessments"][tables["assessments"]["vendor_id"] == vendor_id]
    .sort_values("assessment_date", ascending=False)
)

if assessments.empty:
    st.info(tr("no_assessments"))
else:
    latest = assessments.iloc[0]
    breakdown = domain_breakdown_for_assessment(tables["domain_scores"], latest["assessment_id"])

    with st.container(border=True):
        left, right = st.columns([1, 1])

        with left:
            st.subheader(f"{tr('radar_subheader')} — {latest['assessment_date']}")
            if breakdown.empty:
                st.warning(tr("radar_incomplete"))
            else:
                wrapped_labels = breakdown["domain"].apply(lambda d: translate_domain(d).replace(" ", "<br>"))
                # Explicitly repeat the first point at the end so the hexagon visibly
                # closes -- Plotly's fill="toself" closes the fill area but doesn't
                # reliably draw the final connecting line segment without this.
                r_values = list(breakdown["residual_score"]) + [breakdown["residual_score"].iloc[0]]
                theta_values = list(wrapped_labels) + [wrapped_labels.iloc[0]]
                fig = go.Figure()
                fig.add_trace(go.Scatterpolar(
                    r=r_values,
                    theta=theta_values,
                    fill="toself",
                    name="Residual",
                    line=dict(color=TEAL),
                    fillcolor="rgba(46, 111, 110, 0.30)",
                ))
                fig.update_layout(**themed_layout(
                    polar=dict(
                        radialaxis=dict(visible=True, range=[0, 5]),
                        angularaxis=dict(tickfont=dict(size=11)),
                        bgcolor="#FFFFFF",
                    ),
                    height=440,
                    showlegend=False,
                    margin=dict(t=50, b=50, l=90, r=90),
                ))
                st.plotly_chart(fig, use_container_width=True)
                st.caption(tr("radar_caption"))

        with right:
            st.subheader(tr("domain_detail_subheader"))
            if not breakdown.empty:
                detail = breakdown[["domain", "exposure_rating", "control_rating", "residual_label"]].copy()
                detail["domain"] = detail["domain"].apply(translate_domain)
                detail["residual_label"] = detail["residual_label"].apply(translate_risk_label)
                detail = detail.rename(columns={
                    "domain": tr("col_domain"), "exposure_rating": tr("col_exposure"),
                    "control_rating": tr("col_control"), "residual_label": tr("col_residual"),
                })
                st.table(display_table(detail))

    st.divider()

    with st.container(border=True):
        st.subheader(tr("history_subheader"))
        hist = assessments[["assessment_date", "assessment_type", "assessor_name", "next_due_date", "overall_status"]].copy()
        hist["assessment_type"] = hist["assessment_type"].apply(translate_assessment_type)
        hist["overall_status"] = hist["overall_status"].apply(translate_assessment_status)
        hist = hist.rename(columns={
            "assessment_date": tr("col_date"), "assessment_type": tr("col_type"), "assessor_name": tr("col_assessor"),
            "next_due_date": tr("col_next_due"), "overall_status": tr("col_status"),
        })
        st.table(display_table(hist))

    st.divider()

    with st.container(border=True):
        st.subheader(tr("evidence_subheader"))
        if breakdown.empty:
            st.caption(tr("evidence_incomplete"))
        else:
            ev = tables["evidence"][tables["evidence"]["domain_score_id"].isin(breakdown["domain_score_id"])]
            if ev.empty:
                st.caption(tr("evidence_empty"))
            else:
                evdisp = ev[["evidence_type", "issue_date", "expiry_date", "status"]].copy()
                evdisp["status"] = evdisp["status"].apply(translate_evidence_status)
                evdisp = evdisp.rename(columns={
                    "evidence_type": tr("col_evidence"), "issue_date": tr("col_issued"),
                    "expiry_date": tr("col_expires"), "status": tr("col_status"),
                })
                st.table(display_table(evdisp))

    st.divider()

    with st.container(border=True):
        st.subheader(tr("findings_subheader"))
        f = tables["findings"][tables["findings"]["assessment_id"] == latest["assessment_id"]]
        if f.empty:
            st.success(tr("findings_empty"))
        else:
            fdisp = f[["domain", "severity", "status", "target_remediation_date", "assigned_to", "description"]].copy()
            fdisp["domain"] = fdisp["domain"].apply(translate_domain)
            fdisp["severity"] = fdisp["severity"].apply(translate_risk_label)
            fdisp["status"] = fdisp["status"].apply(translate_finding_status)
            fdisp["assigned_to"] = fdisp["assigned_to"].apply(nowrap)
            fdisp = fdisp.rename(columns={
                "domain": tr("col_domain"), "severity": tr("col_severity"), "status": tr("col_status"),
                "target_remediation_date": tr("col_target_date"), "assigned_to": tr("col_owner"),
                "description": tr("col_description"),
            })
            st.table(display_table(fdisp))
            st.caption(tr("owner_caption"))
