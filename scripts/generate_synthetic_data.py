"""
generate_synthetic_data.py
---------------------------
Builds a synthetic TPRM dataset grounded in realistic wealth-management
vendor categories (custody/clearing, KYC/AML screening, cloud infra,
market data, CRM, portfolio/back-office systems, document management).

Design principle: only RAW inputs are generated (exposure_rating,
control_rating, dates, status text). Nothing here writes a pre-calculated
risk score into the data — that only happens later, in scoring_engine.py,
at query/display time.

Run as:
    python scripts/generate_synthetic_data.py

Produces: data/tprm.duckdb
"""

from __future__ import annotations
import sys
import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

# Allow `import scoring_engine` when run from the project root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scoring"))
import scoring_engine as se  # noqa: E402

RNG_SEED = 42
TODAY = date(2026, 6, 27)

random.seed(RNG_SEED)


# ---------------------------------------------------------------------------
# 1. Vendor master list (curated, not randomized — this is "real" inventory)
# ---------------------------------------------------------------------------
# risk_archetype biases how exposure/control ratings get drawn later:
#   "strong"         -> low exposure, strong controls
#   "weak_controls"  -> elevated exposure, weak controls
#   "concentrated"   -> average elsewhere, deliberately high concentration exposure
#   "average"        -> mixed / middling

VENDORS = [
    # Custody & Clearing
    dict(name="National Bank Independent Network (NBIN)", category="Custody & Clearing", criticality="Critical", sensitivity="Critical", country="Canada", spend=420000, owner="J. Tremblay", archetype="strong"),
    dict(name="Fundserv Inc.", category="Custody & Clearing", criticality="Critical", sensitivity="High", country="Canada", spend=185000, owner="J. Tremblay", archetype="average"),
    dict(name="Broadridge Financial Solutions", category="Custody & Clearing", criticality="Important", sensitivity="High", country="United States", spend=210000, owner="M. Chen", archetype="average"),
    dict(name="CDS Clearing and Depository Services", category="Custody & Clearing", criticality="Critical", sensitivity="Medium", country="Canada", spend=95000, owner="J. Tremblay", archetype="strong"),
    # KYC / AML Screening
    dict(name="Refinitiv World-Check", category="KYC/AML Screening", criticality="Important", sensitivity="Critical", country="United States", spend=68000, owner="S. Okonkwo", archetype="weak_controls"),
    dict(name="LexisNexis Bridger Insight", category="KYC/AML Screening", criticality="Important", sensitivity="Critical", country="United States", spend=54000, owner="S. Okonkwo", archetype="average"),
    dict(name="Trulioo Identity Verification", category="KYC/AML Screening", criticality="Standard", sensitivity="High", country="Canada", spend=31000, owner="S. Okonkwo", archetype="average"),
    # Cloud Infrastructure
    dict(name="Microsoft Azure", category="Cloud Infrastructure", criticality="Critical", sensitivity="Critical", country="United States", spend=240000, owner="R. Patel", archetype="strong"),
    dict(name="Amazon Web Services", category="Cloud Infrastructure", criticality="Important", sensitivity="High", country="United States", spend=95000, owner="R. Patel", archetype="strong"),
    dict(name="Google Cloud Platform", category="Cloud Infrastructure", criticality="Standard", sensitivity="Medium", country="United States", spend=42000, owner="R. Patel", archetype="average"),
    # Market Data & Research
    dict(name="Bloomberg Professional", category="Market Data & Research", criticality="Important", sensitivity="Low", country="United States", spend=156000, owner="M. Chen", archetype="strong"),
    dict(name="Refinitiv Eikon", category="Market Data & Research", criticality="Standard", sensitivity="Low", country="United States", spend=88000, owner="M. Chen", archetype="average"),
    dict(name="Morningstar Direct", category="Market Data & Research", criticality="Standard", sensitivity="Low", country="United States", spend=46000, owner="M. Chen", archetype="average"),
    dict(name="FactSet Research Systems", category="Market Data & Research", criticality="Standard", sensitivity="Low", country="United States", spend=51000, owner="M. Chen", archetype="weak_controls"),
    # CRM / Client Management
    dict(name="Salesforce Financial Services Cloud", category="CRM & Client Management", criticality="Critical", sensitivity="Critical", country="United States", spend=175000, owner="R. Patel", archetype="average"),
    # Portfolio Management / Back Office
    dict(name="Croesus Portfolio Management", category="Portfolio & Back Office", criticality="Critical", sensitivity="Critical", country="Canada", spend=198000, owner="J. Tremblay", archetype="strong"),
    dict(name="NetRep Reporting Systems", category="Portfolio & Back Office", criticality="Important", sensitivity="High", country="Canada", spend=72000, owner="J. Tremblay", archetype="weak_controls"),
    dict(name="Univeris Wealth Management Platform", category="Portfolio & Back Office", criticality="Important", sensitivity="High", country="Canada", spend=110000, owner="J. Tremblay", archetype="average"),
    dict(name="Dataphile Back-Office Systems", category="Portfolio & Back Office", criticality="Standard", sensitivity="Medium", country="Canada", spend=38000, owner="J. Tremblay", archetype="average"),
    # Document Management / e-Signature
    dict(name="DocuSign", category="Document Management", criticality="Important", sensitivity="High", country="United States", spend=29000, owner="S. Okonkwo", archetype="strong"),
    dict(name="Adobe Acrobat Sign", category="Document Management", criticality="Standard", sensitivity="Medium", country="United States", spend=18000, owner="S. Okonkwo", archetype="average"),
    # Compliance / Regulatory
    dict(name="Compliance Science Regulatory Platform", category="Compliance & Regulatory", criticality="Important", sensitivity="High", country="Canada", spend=44000, owner="S. Okonkwo", archetype="average"),
    dict(name="National Registration Database (NRD)", category="Compliance & Regulatory", criticality="Standard", sensitivity="Medium", country="Canada", spend=15000, owner="S. Okonkwo", archetype="strong"),
    # Productivity / Communication
    dict(name="Microsoft 365", category="Productivity & Communication", criticality="Important", sensitivity="Medium", country="United States", spend=62000, owner="R. Patel", archetype="strong"),
    dict(name="Zoom Workplace", category="Productivity & Communication", criticality="Standard", sensitivity="Low", country="United States", spend=21000, owner="R. Patel", archetype="average"),
    # Payments
    dict(name="Interac Corp.", category="Payments", criticality="Critical", sensitivity="High", country="Canada", spend=58000, owner="J. Tremblay", archetype="strong"),
    # HR / Payroll
    dict(name="ADP Canada Payroll Services", category="HR & Payroll", criticality="Standard", sensitivity="High", country="Canada", spend=34000, owner="M. Chen", archetype="average"),
    dict(name="Ceridian Dayforce", category="HR & Payroll", criticality="Standard", sensitivity="Medium", country="Canada", spend=27000, owner="M. Chen", archetype="weak_controls"),
    # Marketing
    dict(name="Mailchimp", category="Marketing", criticality="Standard", sensitivity="Low", country="United States", spend=6000, owner="M. Chen", archetype="strong"),
    # IT Support
    dict(name="Regional IT Managed Services Provider", category="IT Support", criticality="Important", sensitivity="Medium", country="Canada", spend=84000, owner="R. Patel", archetype="weak_controls"),
]

STATUS_POOL_WEIGHTS = [("Active", 0.90), ("Offboarding", 0.07), ("Terminated", 0.03)]


def _weighted_choice(pool):
    items, weights = zip(*pool)
    return random.choices(items, weights=weights, k=1)[0]


def build_vendors_df() -> pd.DataFrame:
    rows = []
    for i, v in enumerate(VENDORS, start=1):
        contract_end = TODAY + timedelta(days=random.randint(-60, 900))
        rows.append(dict(
            vendor_id=i,
            vendor_name=v["name"],
            service_category=v["category"],
            country_of_operation=v["country"],
            criticality_tier_input=v["criticality"],
            data_sensitivity_level=v["sensitivity"],
            annual_spend_cad=v["spend"],
            contract_end_date=contract_end,
            relationship_owner=v["owner"],
            status=_weighted_choice(STATUS_POOL_WEIGHTS),
            _archetype=v["archetype"],  # kept with leading underscore: generation-only, not a real column
        ))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# 2. Domain rating draws, biased by archetype
# ---------------------------------------------------------------------------

ARCHETYPE_BASE = {
    # (exposure_low,exposure_high), (control_low,control_high)
    "strong":        ((1, 3), (3, 5)),
    "weak_controls":  ((3, 5), (1, 3)),
    "concentrated":   ((2, 4), (2, 4)),
    "average":        ((1, 4), (2, 5)),
}


def _draw_rating(bounds: tuple[int, int]) -> int:
    return random.randint(*bounds)


def draw_domain_ratings(archetype: str) -> dict[str, tuple[int, int]]:
    exp_bounds, ctrl_bounds = ARCHETYPE_BASE[archetype]
    ratings = {d: (_draw_rating(exp_bounds), _draw_rating(ctrl_bounds)) for d in se.VALID_DOMAINS}
    # Concentration archetype gets a deliberate concentration spike regardless of base draw
    if archetype == "concentrated":
        ratings["concentration"] = (5, random.randint(1, 2))
    return ratings


# ---------------------------------------------------------------------------
# 3. Assessments, domain_scores, evidence, findings
# ---------------------------------------------------------------------------

ASSESSOR_NAMES = ["J. Tremblay", "M. Chen", "S. Okonkwo", "R. Patel", "External Consultant - GRC Advisory"]

EVIDENCE_BY_DOMAIN = {
    "cybersecurity": [("SOC 2 Type II Report", 365), ("Penetration Test Summary", 365)],
    "financial_health": [("Audited Financial Statements", 365)],
    "business_continuity": [("BCP/DR Test Report", 365)],
    "compliance": [("Regulatory Attestation Letter", 365)],
}


def build_assessment_history(vendors_df: pd.DataFrame):
    assessments_rows, domain_rows, evidence_rows, findings_rows = [], [], [], []
    assessment_id, domain_score_id, evidence_id, finding_id = 1, 1, 1, 1

    for _, vendor in vendors_df.iterrows():
        tier_info = se.tier_vendor(vendor["criticality_tier_input"], vendor["data_sensitivity_level"])
        cadence_days = tier_info["reassessment_cadence_days"] or 1095  # Tier 3 ad hoc ~ treat as 3yr for spacing

        n_assessments = 1 if tier_info["tier"] == "Tier 3" else random.choice([1, 2])

        # Decide explicitly whether THIS vendor is currently overdue, independent of
        # the assessment-stacking math below. ~20% of Tier 1/2 vendors land overdue.
        force_overdue = tier_info["tier"] in ("Tier 1", "Tier 2") and random.random() < 0.20
        if force_overdue:
            # Latest assessment happened longer ago than the cadence allows -> next_due in the past
            days_since_latest = cadence_days + random.randint(15, 150)
        else:
            # Comfortably within the current cycle -> next_due safely in the future
            days_since_latest = random.randint(20, max(21, cadence_days - 45))

        latest_assessment_date = TODAY - timedelta(days=days_since_latest)

        # Step backward from the latest assessment to build any prior assessment history
        assessment_dates = [latest_assessment_date]
        d = latest_assessment_date
        for _k in range(n_assessments - 1):
            d = d - timedelta(days=cadence_days + random.randint(-20, 20))
            assessment_dates.insert(0, d)

        for k, assessment_date in enumerate(assessment_dates):
            next_due = assessment_date + timedelta(days=cadence_days)
            is_latest = (k == n_assessments - 1)

            assessments_rows.append(dict(
                assessment_id=assessment_id,
                vendor_id=vendor["vendor_id"],
                assessment_type="Initial" if k == 0 else random.choice(["Annual", "Triggered"]),
                assessment_date=assessment_date,
                next_due_date=next_due,
                assessor_name=random.choice(ASSESSOR_NAMES),
                overall_status="Completed" if assessment_date <= TODAY else "Scheduled",
            ))

            ratings = draw_domain_ratings(vendor["_archetype"])
            for domain, (exposure, control) in ratings.items():
                domain_rows.append(dict(
                    domain_score_id=domain_score_id,
                    assessment_id=assessment_id,
                    domain=domain,
                    exposure_rating=exposure,
                    control_rating=control,
                    assessor_notes="",
                ))

                # Evidence (only for domains where a document naturally applies)
                for ev_type, validity_days in EVIDENCE_BY_DOMAIN.get(domain, []):
                    issue_date = assessment_date - timedelta(days=random.randint(0, 30))
                    expiry_date = issue_date + timedelta(days=validity_days)
                    # weak_controls vendors more likely to have let evidence lapse
                    lapse_chance = 0.35 if vendor["_archetype"] == "weak_controls" else 0.10
                    if is_latest and random.random() < lapse_chance:
                        expiry_date = TODAY - timedelta(days=random.randint(1, 120))
                    evidence_rows.append(dict(
                        evidence_id=evidence_id,
                        domain_score_id=domain_score_id,
                        evidence_type=ev_type,
                        issue_date=issue_date,
                        expiry_date=expiry_date,
                        status="Expired" if expiry_date < TODAY else "Valid",
                    ))
                    evidence_id += 1

                # Findings raised only where residual risk is Medium or worse
                residual = se.score_domain(exposure, control)
                if residual >= 3 and is_latest:
                    severity_map = {3: "Medium", 4: "High", 5: "Critical"}
                    remediation_window = {3: 180, 4: 60, 5: 30}
                    severity = severity_map[residual]
                    target_date = assessment_date + timedelta(days=remediation_window[residual])
                    days_past_target = (TODAY - target_date).days

                    # Status probability shifts with elapsed time: not-yet-due findings are
                    # mostly still open/in progress; the further past target date we are, the
                    # more likely it's been resolved -- leaving a genuine minority "overdue" tail.
                    if days_past_target < 0:
                        weights = [0.50, 0.40, 0.10]
                    elif days_past_target < 60:
                        weights = [0.25, 0.35, 0.40]
                    else:
                        weights = [0.08, 0.12, 0.80]
                    status = random.choices(["Open", "In Progress", "Remediated"], weights=weights, k=1)[0]
                    findings_rows.append(dict(
                        finding_id=finding_id,
                        assessment_id=assessment_id,
                        domain=domain,
                        severity=severity,
                        description=f"{severity} severity gap identified in {domain.replace('_', ' ')} during {assessment_date.isoformat()} assessment.",
                        target_remediation_date=target_date,
                        status=status,
                        assigned_to=vendor["relationship_owner"],
                    ))
                    finding_id += 1

                domain_score_id += 1
            assessment_id += 1

    return (
        pd.DataFrame(assessments_rows),
        pd.DataFrame(domain_rows),
        pd.DataFrame(evidence_rows),
        pd.DataFrame(findings_rows),
    )


# ---------------------------------------------------------------------------
# 4. KRI snapshot history (simplified backfill for trend charts)
# ---------------------------------------------------------------------------

def build_kri_history(vendors_df, assessments_df, domain_scores_df, findings_df, evidence_df) -> pd.DataFrame:
    """
    Computes today's KRI snapshot for real, then walks backward month by month
    with small random steps so the trend charts have something to plot. This
    backfill is a simplification, not a reconstruction of true historical state --
    worth saying out loud if asked in an interview.

    Steps are integer (+/-1) for the vendor-count KRI and percentage drift for
    the rest -- using percentage drift on a small integer count was the original
    bug (a +/-15% nudge on a value of 3 always rounds back to 3, so the line
    could never move).
    """
    rows = []
    today_kris = se.compute_kris(vendors_df, assessments_df, domain_scores_df, findings_df, evidence_df, as_of_date=TODAY)

    for kri in today_kris:
        rows.append(dict(kri_id=None, vendor_id=None, **kri))

    current_values = {kri["kri_key"]: kri["value"] for kri in today_kris}
    for months_back in range(1, 6):
        snapshot_date = TODAY - timedelta(days=30 * months_back)
        for kri in today_kris:
            key = kri["kri_key"]
            if key == "high_critical_vendor_count":
                step = random.choice([-1, 0, 0, 0, 1])
                new_value = max(0, current_values[key] + step)
            else:
                drift = random.uniform(-0.12, 0.12)
                new_value = min(100.0, max(0.0, round(current_values[key] * (1 + drift), 1)))
            current_values[key] = new_value
            rows.append(dict(
                kri_id=None,
                vendor_id=None,
                kri_key=key,
                kri_name=kri["kri_name"],
                measurement_date=snapshot_date,
                value=new_value,
                threshold_amber=kri["threshold_amber"],
                threshold_red=kri["threshold_red"],
                status=se._status(new_value, kri["threshold_amber"], kri["threshold_red"]),
                context=kri.get("context"),
            ))

    df = pd.DataFrame(rows).sort_values(["kri_key", "measurement_date"]).reset_index(drop=True)
    df["kri_id"] = range(1, len(df) + 1)
    return df


# ---------------------------------------------------------------------------
# 5. Build everything + persist to DuckDB
# ---------------------------------------------------------------------------

def build_all_dataframes():
    vendors_df = build_vendors_df()
    assessments_df, domain_scores_df, evidence_df, findings_df = build_assessment_history(vendors_df)
    kris_df = build_kri_history(vendors_df, assessments_df, domain_scores_df, findings_df, evidence_df)

    # Drop the generation-only helper column before persisting
    vendors_clean = vendors_df.drop(columns=["_archetype"])

    return dict(
        vendors=vendors_clean,
        assessments=assessments_df,
        domain_scores=domain_scores_df,
        evidence=evidence_df,
        findings=findings_df,
        kris=kris_df,
    )


DDL = """
CREATE TABLE vendors (
    vendor_id INTEGER PRIMARY KEY,
    vendor_name VARCHAR NOT NULL,
    service_category VARCHAR,
    country_of_operation VARCHAR,
    criticality_tier_input VARCHAR,
    data_sensitivity_level VARCHAR,
    annual_spend_cad DECIMAL(12,2),
    contract_end_date DATE,
    relationship_owner VARCHAR,
    status VARCHAR
);

CREATE TABLE assessments (
    assessment_id INTEGER PRIMARY KEY,
    vendor_id INTEGER REFERENCES vendors(vendor_id),
    assessment_type VARCHAR,
    assessment_date DATE,
    next_due_date DATE,
    assessor_name VARCHAR,
    overall_status VARCHAR
);

CREATE TABLE domain_scores (
    domain_score_id INTEGER PRIMARY KEY,
    assessment_id INTEGER REFERENCES assessments(assessment_id),
    domain VARCHAR,
    exposure_rating INTEGER,
    control_rating INTEGER,
    assessor_notes VARCHAR
);

CREATE TABLE evidence (
    evidence_id INTEGER PRIMARY KEY,
    domain_score_id INTEGER REFERENCES domain_scores(domain_score_id),
    evidence_type VARCHAR,
    issue_date DATE,
    expiry_date DATE,
    status VARCHAR
);

CREATE TABLE findings (
    finding_id INTEGER PRIMARY KEY,
    assessment_id INTEGER REFERENCES assessments(assessment_id),
    domain VARCHAR,
    severity VARCHAR,
    description VARCHAR,
    target_remediation_date DATE,
    status VARCHAR,
    assigned_to VARCHAR
);

CREATE TABLE kris (
    kri_id INTEGER PRIMARY KEY,
    vendor_id INTEGER REFERENCES vendors(vendor_id),
    kri_key VARCHAR,
    kri_name VARCHAR,
    measurement_date DATE,
    value DECIMAL(10,2),
    threshold_amber DECIMAL(10,2),
    threshold_red DECIMAL(10,2),
    status VARCHAR,
    context VARCHAR
);
"""


def write_to_duckdb(dataframes: dict[str, pd.DataFrame], db_path: str) -> None:
    import duckdb  # imported here so this script can be unit-tested without duckdb installed

    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(db_path)
    con.execute("DROP TABLE IF EXISTS evidence")
    con.execute("DROP TABLE IF EXISTS findings")
    con.execute("DROP TABLE IF EXISTS domain_scores")
    con.execute("DROP TABLE IF EXISTS kris")
    con.execute("DROP TABLE IF EXISTS assessments")
    con.execute("DROP TABLE IF EXISTS vendors")
    con.execute(DDL)

    # DuckDB's replacement scan picks up local dataframe variables referenced by name
    vendors_df = dataframes["vendors"]
    assessments_df = dataframes["assessments"]
    domain_scores_df = dataframes["domain_scores"]
    evidence_df = dataframes["evidence"]
    findings_df = dataframes["findings"]
    kris_df = dataframes["kris"]

    con.execute("INSERT INTO vendors SELECT * FROM vendors_df")
    con.execute("INSERT INTO assessments SELECT * FROM assessments_df")
    con.execute("INSERT INTO domain_scores SELECT * FROM domain_scores_df")
    con.execute("INSERT INTO evidence SELECT * FROM evidence_df")
    con.execute("INSERT INTO findings SELECT * FROM findings_df")
    con.execute("INSERT INTO kris SELECT * FROM kris_df")

    con.close()
    print(f"Wrote {sum(len(df) for df in dataframes.values())} rows across 6 tables to {db_path}")


if __name__ == "__main__":
    dfs = build_all_dataframes()
    for name, df in dfs.items():
        print(f"{name}: {len(df)} rows")
    write_to_duckdb(dfs, str(Path(__file__).resolve().parent.parent / "data" / "tprm.duckdb"))
