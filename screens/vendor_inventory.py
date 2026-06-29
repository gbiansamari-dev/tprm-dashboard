"""
screens/vendor_inventory.py — Vendor Inventory & Tiering
"""
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from common.data_access import load_tables  # noqa: E402
from common.risk_views import vendor_overall_risk_table, nowrap  # noqa: E402
from common.i18n import (  # noqa: E402
    tr,
    translate_tier,
    translate_risk_label,
    translate_cadence,
    translate_vendor_status,
)

st.title(tr("inventory_title"))

tables = load_tables()
risk_df = vendor_overall_risk_table(tables["vendors"], tables["assessments"], tables["domain_scores"])


def checkbox_filter(label: str, options: list, state_prefix: str, default_selected=None, display_func=None) -> list:
    """
    A compact, single-line filter: a button reading 'Label (n/total)' that opens
    a popover with one checkbox per option. The underlying option values used for
    filtering stay in English (so the data-matching logic never changes with
    language); display_func only translates what's shown as the checkbox label.
    """
    options = list(options)
    display_func = display_func or (lambda x: x)
    default_set = set(default_selected) if default_selected is not None else set(options)
    for opt in options:
        key = f"{state_prefix}_{opt}"
        if key not in st.session_state:
            st.session_state[key] = opt in default_set

    selected_count = sum(1 for opt in options if st.session_state.get(f"{state_prefix}_{opt}", True))
    with st.popover(f"{label} ({selected_count}/{len(options)})", use_container_width=True):
        for opt in options:
            st.checkbox(display_func(opt), key=f"{state_prefix}_{opt}")

    return [opt for opt in options if st.session_state.get(f"{state_prefix}_{opt}", True)]


with st.container(border=True):
    col1, col2, col3 = st.columns(3)
    all_tiers = sorted(risk_df["tier"].dropna().unique())
    all_categories = sorted(risk_df["service_category"].dropna().unique())
    all_statuses = sorted(risk_df["status"].dropna().unique())

    with col1:
        tier_filter = checkbox_filter(tr("filter_tier"), all_tiers, "tier_filter", display_func=translate_tier)
    with col2:
        category_filter = checkbox_filter(tr("filter_category"), all_categories, "category_filter")
    with col3:
        default_status = ["Active"] if "Active" in all_statuses else all_statuses
        status_filter = checkbox_filter(
            tr("filter_status"), all_statuses, "status_filter",
            default_selected=default_status, display_func=translate_vendor_status,
        )

    filtered = risk_df[
        risk_df["tier"].isin(tier_filter)
        & risk_df["service_category"].isin(category_filter)
        & risk_df["status"].isin(status_filter)
    ].sort_values(["tier", "vendor_name"])

    st.caption(tr("vendor_count_caption").format(n=len(filtered)))

    display_cols = {
        "vendor_name": tr("col_vendor"),
        "service_category": tr("col_category"),
        "country_of_operation": tr("col_country"),
        "tier": tr("col_tier"),
        "reassessment_cadence": tr("col_cadence"),
        "overall_label": tr("col_residual"),
        "annual_spend_cad": tr("col_spend"),
        "relationship_owner": tr("col_owner"),
    }
    table_df = filtered[list(display_cols.keys())].rename(columns=display_cols).copy()

    col_vendor, col_category, col_country = tr("col_vendor"), tr("col_category"), tr("col_country")
    col_tier, col_cadence, col_residual = tr("col_tier"), tr("col_cadence"), tr("col_residual")
    col_spend, col_owner = tr("col_spend"), tr("col_owner")

    table_df[col_tier] = table_df[col_tier].apply(translate_tier)
    table_df[col_cadence] = table_df[col_cadence].apply(translate_cadence)
    table_df[col_residual] = table_df[col_residual].apply(translate_risk_label)
    table_df[col_spend] = table_df[col_spend].apply(lambda v: f"${v:,.0f}")
    table_df[col_owner] = table_df[col_owner].apply(nowrap)

    # Sortable by clicking any column header -- the trade-off, honestly stated:
    # unlike the static tables elsewhere in this app, this grid doesn't guarantee
    # a very long name never gets an ellipsis (Streamlit doesn't support
    # guaranteed cell text-wrapping in the sortable grid as of this build).
    # Wide columns below are sized generously to minimize that as much as possible.
    st.dataframe(
        table_df,
        hide_index=True,
        use_container_width=True,
        height=38 + 35 * len(table_df),
        column_config={
            col_vendor: st.column_config.TextColumn(width="large"),
            col_category: st.column_config.TextColumn(width="large"),
            col_country: st.column_config.TextColumn(width="small"),
            col_tier: st.column_config.TextColumn(width="small"),
            col_cadence: st.column_config.TextColumn(width="medium"),
            col_residual: st.column_config.TextColumn(width="small"),
            col_spend: st.column_config.TextColumn(width="medium"),
            col_owner: st.column_config.TextColumn(width="small"),
        },
    )
