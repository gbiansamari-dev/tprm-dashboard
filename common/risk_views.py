"""
risk_views.py
-------------
Pure pandas + scoring_engine logic. Deliberately has ZERO Streamlit or DuckDB
imports, so every function here is testable with plain DataFrames, independent
of the UI or the database. The Streamlit pages call into this module rather
than computing anything risk-related themselves.
"""

from __future__ import annotations
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scoring"))
import scoring_engine as se  # noqa: E402


def vendor_tier_table(vendors_df: pd.DataFrame) -> pd.DataFrame:
    """Adds computed 'tier' and 'reassessment_cadence' columns -- never stored, always derived."""
    if vendors_df.empty:
        return vendors_df.assign(tier=pd.Series(dtype="object"), reassessment_cadence=pd.Series(dtype="object"))
    tiers = vendors_df.apply(
        lambda r: se.tier_vendor(r["criticality_tier_input"], r["data_sensitivity_level"]), axis=1
    )
    out = vendors_df.copy()
    out["tier"] = tiers.apply(lambda t: t["tier"])
    out["reassessment_cadence"] = tiers.apply(lambda t: t["reassessment_cadence_label"])
    return out


def latest_assessment_per_vendor(assessments_df: pd.DataFrame) -> pd.DataFrame:
    if assessments_df.empty:
        return assessments_df
    return assessments_df.sort_values("assessment_date").groupby("vendor_id").tail(1)


def vendor_overall_risk_table(
    vendors_df: pd.DataFrame, assessments_df: pd.DataFrame, domain_scores_df: pd.DataFrame
) -> pd.DataFrame:
    """
    One row per vendor (left-joined onto vendors_df) with the overall residual score/label
    computed from each vendor's most recent COMPLETE assessment (all 6 domains present).
    Vendors with no qualifying assessment get null overall_score/overall_label/escalated.
    """
    vendors_tiered = vendor_tier_table(vendors_df)
    latest = latest_assessment_per_vendor(assessments_df)

    rows = []
    for _, a_row in latest.iterrows():
        d_rows = domain_scores_df[domain_scores_df["assessment_id"] == a_row["assessment_id"]]
        if len(d_rows) < len(se.VALID_DOMAINS):
            continue
        ratings = {
            r["domain"]: (int(r["exposure_rating"]), int(r["control_rating"]))
            for _, r in d_rows.iterrows()
        }
        try:
            result = se.score_assessment(ratings)
        except ValueError:
            continue
        rows.append(dict(
            vendor_id=a_row["vendor_id"],
            latest_assessment_id=a_row["assessment_id"],
            latest_assessment_date=a_row["assessment_date"],
            overall_score=result["overall_score"],
            overall_label=result["overall_label"],
            escalated=result["escalated"],
        ))

    risk_df = pd.DataFrame(rows)
    if risk_df.empty:
        merged = vendors_tiered.copy()
        for col in ["latest_assessment_id", "latest_assessment_date", "overall_score", "overall_label", "escalated"]:
            merged[col] = None
        return merged

    return vendors_tiered.merge(risk_df, on="vendor_id", how="left")


def domain_breakdown_for_assessment(domain_scores_df: pd.DataFrame, assessment_id) -> pd.DataFrame:
    """One row per domain with exposure, control, and the computed residual for a single assessment."""
    rows = domain_scores_df[domain_scores_df["assessment_id"] == assessment_id].copy()
    if rows.empty:
        return rows
    rows["residual_score"] = rows.apply(
        lambda r: se.score_domain(int(r["exposure_rating"]), int(r["control_rating"])), axis=1
    )
    rows["residual_label"] = rows["residual_score"].apply(se.residual_label)
    return rows


def nowrap(text) -> str:
    """Replaces spaces with non-breaking spaces so short text (e.g. 'J. Tremblay')
    never wraps onto two lines inside a narrow table column."""
    return str(text).replace(" ", "\u00A0")


def display_table(df):
    """
    Returns a pandas Styler with the index hidden, ready for st.table().
    We use st.table (not st.dataframe) for every reference list in this app:
    it renders every row with no internal scrollbar, and wraps long text in a
    cell instead of truncating it with an ellipsis -- both were real
    complaints about the interactive grid version.
    """
    return df.style.hide(axis="index")


def format_domain_label(domain_key: str) -> str:
    """'business_continuity' -> 'Business Continuity'"""
    return domain_key.replace("_", " ").title()
