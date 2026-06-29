"""
scoring_engine.py
------------------
All TPRM risk-scoring logic lives here, deliberately separated from the
data layer (DuckDB) and the UI layer (Streamlit). Nothing in here touches
a database or a dataframe column called "risk_score" — every score is
derived on the fly from raw exposure/control inputs.

This module has zero dependencies beyond the standard library, except
`compute_kris`, which expects pandas DataFrames (matching the shape of
the `vendors`, `assessments`, `domain_scores`, `findings`, and `evidence`
tables) so it can be tested independently of DuckDB.
"""

from __future__ import annotations
from datetime import date, datetime
from typing import Optional

import pandas as pd


# ---------------------------------------------------------------------------
# 1. Vendor inherent tiering
# ---------------------------------------------------------------------------

CRITICALITY_POINTS = {"Critical": 3, "Important": 2, "Standard": 1}
SENSITIVITY_POINTS = {"Critical": 3, "High": 2, "Medium": 1, "Low": 0}


def tier_vendor(criticality: str, data_sensitivity: str) -> dict:
    """
    Computes a vendor's inherent tier from its two raw, static attributes.
    This is intentionally NOT stored on the vendors table — it's derived
    every time, same principle as the domain scores.
    """
    if criticality not in CRITICALITY_POINTS:
        raise ValueError(f"Unknown criticality '{criticality}'. Expected one of {list(CRITICALITY_POINTS)}")
    if data_sensitivity not in SENSITIVITY_POINTS:
        raise ValueError(f"Unknown data_sensitivity '{data_sensitivity}'. Expected one of {list(SENSITIVITY_POINTS)}")

    tier_score = CRITICALITY_POINTS[criticality] + SENSITIVITY_POINTS[data_sensitivity]

    if tier_score >= 5:
        tier, cadence_days, cadence_label = "Tier 1", 365, "Annual"
    elif tier_score >= 3:
        tier, cadence_days, cadence_label = "Tier 2", 730, "Every 2 years"
    else:
        tier, cadence_days, cadence_label = "Tier 3", None, "Ad hoc / light touch"

    return {
        "tier_score": tier_score,
        "tier": tier,
        "reassessment_cadence_days": cadence_days,
        "reassessment_cadence_label": cadence_label,
    }


# ---------------------------------------------------------------------------
# 2. Domain residual risk — the 5x5 matrix
# ---------------------------------------------------------------------------

# Indexed [exposure_rating - 1][control_rating - 1] -> residual score (1-5)
# Hand-authored, not formula-derived — see architecture doc section 3.2.
RESIDUAL_MATRIX = [
    # control: 1   2   3   4   5
    [1, 1, 1, 1, 1],   # exposure 1
    [2, 2, 1, 1, 1],   # exposure 2
    [3, 3, 2, 2, 1],   # exposure 3
    [4, 4, 3, 2, 2],   # exposure 4
    [5, 5, 4, 3, 2],   # exposure 5
]

RESIDUAL_LABELS = {1: "Very Low", 2: "Low", 3: "Medium", 4: "High", 5: "Critical"}

VALID_DOMAINS = (
    "financial_health",
    "cybersecurity",
    "concentration",
    "geographic",
    "business_continuity",
    "compliance",
)

DOMAIN_WEIGHTS = {
    "cybersecurity": 0.25,
    "financial_health": 0.20,
    "concentration": 0.15,
    "business_continuity": 0.15,
    "compliance": 0.15,
    "geographic": 0.10,
}
assert abs(sum(DOMAIN_WEIGHTS.values()) - 1.0) < 1e-9, "Domain weights must sum to 1.0"


def _validate_rating(value: int, name: str) -> None:
    if value not in (1, 2, 3, 4, 5):
        raise ValueError(f"{name} must be an integer 1-5, got {value!r}")


def score_domain(exposure_rating: int, control_rating: int) -> int:
    """Looks up residual risk (1-5) for one domain from raw exposure/control ratings."""
    _validate_rating(exposure_rating, "exposure_rating")
    _validate_rating(control_rating, "control_rating")
    return RESIDUAL_MATRIX[exposure_rating - 1][control_rating - 1]


def residual_label(score: int) -> str:
    _validate_rating(score, "score")
    return RESIDUAL_LABELS[score]


# ---------------------------------------------------------------------------
# 3. Vendor overall residual risk — weighted aggregation + escalation rule
# ---------------------------------------------------------------------------

def score_assessment(domain_ratings: dict[str, tuple[int, int]]) -> dict:
    """
    domain_ratings: {"cybersecurity": (exposure, control), "financial_health": (exposure, control), ...}
    All six VALID_DOMAINS keys are required.

    Returns a full breakdown: per-domain residuals, the weighted raw score,
    the rounded overall score/label, and whether the escalation rule fired.
    """
    missing = set(VALID_DOMAINS) - set(domain_ratings)
    if missing:
        raise ValueError(f"Missing domain ratings for: {sorted(missing)}")

    domain_residuals = {
        domain: score_domain(*domain_ratings[domain]) for domain in VALID_DOMAINS
    }

    weighted_raw = sum(
        domain_residuals[domain] * DOMAIN_WEIGHTS[domain] for domain in VALID_DOMAINS
    )

    overall_score = max(1, min(5, round(weighted_raw)))

    escalated = False
    if any(score == 5 for score in domain_residuals.values()):
        if overall_score < 4:
            overall_score = 4
        escalated = True

    return {
        "domain_residuals": domain_residuals,
        "domain_labels": {d: residual_label(s) for d, s in domain_residuals.items()},
        "weighted_raw": round(weighted_raw, 2),
        "overall_score": overall_score,
        "overall_label": residual_label(overall_score),
        "escalated": escalated,
    }


# ---------------------------------------------------------------------------
# 4. KRIs — computed from pandas DataFrames (pulled from DuckDB upstream)
# ---------------------------------------------------------------------------

KRI_DEFINITIONS = {
    "pct_tier1_overdue": {"label": "% Tier 1 vendors with overdue assessment", "amber": 10.0, "red": 20.0},
    "pct_expired_evidence": {"label": "% Tier 1/2 vendors with expired critical evidence", "amber": 5.0, "red": 15.0},
    "max_concentration_pct": {"label": "Top single country/provider concentration (% of Tier 1 spend)", "amber": 30.0, "red": 50.0},
    "pct_overdue_findings": {"label": "% open findings past target remediation date", "amber": 15.0, "red": 30.0},
    "high_critical_vendor_count": {"label": "Vendors at residual High/Critical (count)", "amber": None, "red": None},
}


def _status(value: float, amber: Optional[float], red: Optional[float]) -> str:
    if red is not None and value > red:
        return "Red"
    if amber is not None and value > amber:
        return "Amber"
    return "Green"


def compute_kris(
    vendors_df: pd.DataFrame,
    assessments_df: pd.DataFrame,
    domain_scores_df: pd.DataFrame,
    findings_df: pd.DataFrame,
    evidence_df: pd.DataFrame,
    as_of_date: Optional[date] = None,
) -> list[dict]:
    """
    Computes the five portfolio-level KRIs as of a given date (defaults to today).
    Expects column names matching the data model:
      vendors_df:        vendor_id, criticality_tier_input, data_sensitivity_level,
                          country_of_operation, annual_spend_cad, status
      assessments_df:     assessment_id, vendor_id, next_due_date, overall_status
      domain_scores_df:   domain_score_id, assessment_id, domain, exposure_rating, control_rating
      findings_df:        finding_id, assessment_id, target_remediation_date, status
      evidence_df:        evidence_id, domain_score_id, expiry_date, status
    """
    as_of = as_of_date or date.today()
    as_of_ts = pd.Timestamp(as_of)
    results = []

    # --- Compute vendor tier for every vendor up front ---
    tiers = vendors_df.apply(
        lambda r: tier_vendor(r["criticality_tier_input"], r["data_sensitivity_level"])["tier"],
        axis=1,
    )
    vendors_df = vendors_df.assign(_tier=tiers)
    tier1_vendor_ids = set(vendors_df.loc[vendors_df["_tier"] == "Tier 1", "vendor_id"])

    # --- KRI 1: % Tier 1 vendors with assessment overdue ---
    if tier1_vendor_ids:
        latest_due = (
            assessments_df[assessments_df["vendor_id"].isin(tier1_vendor_ids)]
            .groupby("vendor_id")["next_due_date"]
            .max()
        )
        overdue_count = (pd.to_datetime(latest_due) < as_of_ts).sum()
        pct_overdue = 100.0 * overdue_count / len(tier1_vendor_ids)
    else:
        pct_overdue = 0.0
    results.append(_build_kri_result("pct_tier1_overdue", pct_overdue, as_of))

    # --- KRI 2: % of Tier 1/2 vendors with at least one expired critical evidence item on their LATEST assessment ---
    # Scoped to Tier 1/2 deliberately: Tier 3's multi-year ad-hoc cycle means 365-day evidence
    # validity would *always* look "expired" between cycles -- that's a tiering mismatch, not
    # a genuine control failure, so it would just add noise to this KRI.
    tier12_vendor_ids = set(vendors_df.loc[vendors_df["_tier"].isin(["Tier 1", "Tier 2"]), "vendor_id"])

    if not assessments_df.empty:
        latest_assessment_ids = set(
            assessments_df.sort_values("assessment_date").groupby("vendor_id").tail(1)["assessment_id"]
        )
    else:
        latest_assessment_ids = set()

    evidence_with_assessment = evidence_df.merge(
        domain_scores_df[["domain_score_id", "assessment_id"]], on="domain_score_id", how="left"
    ).merge(assessments_df[["assessment_id", "vendor_id"]], on="assessment_id", how="left")
    evidence_current = evidence_with_assessment[
        evidence_with_assessment["assessment_id"].isin(latest_assessment_ids)
        & evidence_with_assessment["vendor_id"].isin(tier12_vendor_ids)
    ]
    expired = evidence_current[pd.to_datetime(evidence_current["expiry_date"]) < as_of_ts]
    vendors_with_expired = expired["vendor_id"].nunique()
    total_scoped_vendors = len(tier12_vendor_ids) or 1
    pct_expired = 100.0 * vendors_with_expired / total_scoped_vendors
    results.append(_build_kri_result("pct_expired_evidence", pct_expired, as_of))

    # --- KRI 3: top single country/provider concentration (% of Tier 1 spend) ---
    tier1_vendors = vendors_df[vendors_df["_tier"] == "Tier 1"]
    total_tier1_spend = tier1_vendors["annual_spend_cad"].sum()
    if total_tier1_spend > 0:
        by_country = tier1_vendors.groupby("country_of_operation")["annual_spend_cad"].sum()
        top_country = by_country.idxmax()
        max_concentration = 100.0 * by_country.max() / total_tier1_spend
    else:
        top_country = None
        max_concentration = 0.0
    results.append(_build_kri_result("max_concentration_pct", max_concentration, as_of, context=top_country))

    # --- KRI 4: % open findings past target remediation date ---
    open_findings = findings_df[findings_df["status"].isin(["Open", "In Progress"])]
    if len(open_findings) > 0:
        overdue_findings = (pd.to_datetime(open_findings["target_remediation_date"]) < as_of_ts).sum()
        pct_overdue_findings = 100.0 * overdue_findings / len(open_findings)
    else:
        pct_overdue_findings = 0.0
    results.append(_build_kri_result("pct_overdue_findings", pct_overdue_findings, as_of))

    # --- KRI 5: count of vendors currently at High/Critical overall residual ---
    high_critical_count = _count_high_critical_vendors(assessments_df, domain_scores_df)
    results.append(_build_kri_result("high_critical_vendor_count", high_critical_count, as_of))

    return results


def _build_kri_result(key: str, value: float, as_of: date, context: Optional[str] = None) -> dict:
    definition = KRI_DEFINITIONS[key]
    return {
        "kri_key": key,
        "kri_name": definition["label"],
        "measurement_date": as_of,
        "value": round(value, 1),
        "threshold_amber": definition["amber"],
        "threshold_red": definition["red"],
        "status": _status(value, definition["amber"], definition["red"]),
        "context": context,
    }


def _count_high_critical_vendors(assessments_df: pd.DataFrame, domain_scores_df: pd.DataFrame) -> int:
    """For each vendor, scores their most recent assessment and counts High/Critical results."""
    if assessments_df.empty:
        return 0

    latest = (
        assessments_df.sort_values("assessment_date")
        .groupby("vendor_id")
        .tail(1)[["assessment_id", "vendor_id"]]
    )

    count = 0
    for _, row in latest.iterrows():
        domain_rows = domain_scores_df[domain_scores_df["assessment_id"] == row["assessment_id"]]
        if len(domain_rows) < len(VALID_DOMAINS):
            continue  # incomplete assessment, skip
        ratings = {
            r["domain"]: (int(r["exposure_rating"]), int(r["control_rating"]))
            for _, r in domain_rows.iterrows()
        }
        try:
            result = score_assessment(ratings)
        except ValueError:
            continue
        if result["overall_score"] >= 4:
            count += 1
    return count
