"""
i18n.py
-------
Bilingual (English/French) support for the dashboard's UI text.

Design choice: scoring_engine.py and risk_views.py keep computing everything
in English internally ("Tier 1", "Very Low", "cybersecurity", etc.) -- that
logic is untouched. This module only translates DISPLAY text, at the point
each screen renders something. That keeps the scoring/data layer simple and
language-agnostic, and means this file can be wrong without ever affecting
a single calculated number.

Scope: UI chrome (titles, labels, captions, column headers, computed category
labels like tier/risk/status/domain) is translated. Raw data values --
vendor names, service categories, countries, owner names -- are NOT
translated; they're literal data, not narrative text.
"""

import streamlit as st

LANG_OPTIONS = ["EN", "FR"]


def current_lang() -> str:
    return st.session_state.get("lang", "EN")


def tr(key: str) -> str:
    lang = "fr" if current_lang() == "FR" else "en"
    return TRANSLATIONS[lang].get(key, TRANSLATIONS["en"].get(key, key))


# ---------------------------------------------------------------------------
# Computed-value translation maps (tier, risk label, status, domain)
# ---------------------------------------------------------------------------

_TIER_FR = {"Tier 1": "Palier 1", "Tier 2": "Palier 2", "Tier 3": "Palier 3"}

_RISK_LABEL_FR = {
    "Very Low": "Très faible",
    "Low": "Faible",
    "Medium": "Moyen",
    "High": "Élevé",
    "Critical": "Critique",
}

_STATUS_FR = {"Green": "Vert", "Amber": "Ambre", "Red": "Rouge"}

_DOMAIN_FR = {
    "financial_health": "Santé financière",
    "cybersecurity": "Cybersécurité",
    "concentration": "Concentration",
    "geographic": "Géographique",
    "business_continuity": "Continuité des activités",
    "compliance": "Conformité",
}

_CADENCE_FR = {
    "Annual": "Annuelle",
    "Every 2 years": "Tous les 2 ans",
    "Ad hoc / light touch": "Au besoin / allégée",
}

_VENDOR_STATUS_FR = {"Active": "Actif", "Offboarding": "Désengagement", "Terminated": "Résilié"}

_ASSESSMENT_STATUS_FR = {"Completed": "Terminée", "Scheduled": "Planifiée"}
_ASSESSMENT_TYPE_FR = {"Initial": "Initiale", "Annual": "Annuelle", "Triggered": "Déclenchée"}
_EVIDENCE_STATUS_FR = {"Expired": "Expirée", "Valid": "Valide"}
_FINDING_STATUS_FR = {"Open": "Ouvert", "In Progress": "En cours", "Remediated": "Corrigé"}


def translate_vendor_status(status: str) -> str:
    return _VENDOR_STATUS_FR.get(status, status) if current_lang() == "FR" else status


def translate_assessment_status(status: str) -> str:
    return _ASSESSMENT_STATUS_FR.get(status, status) if current_lang() == "FR" else status


def translate_assessment_type(t: str) -> str:
    return _ASSESSMENT_TYPE_FR.get(t, t) if current_lang() == "FR" else t


def translate_evidence_status(status: str) -> str:
    return _EVIDENCE_STATUS_FR.get(status, status) if current_lang() == "FR" else status


def translate_finding_status(status: str) -> str:
    return _FINDING_STATUS_FR.get(status, status) if current_lang() == "FR" else status


_COUNTRY_FR = {"Canada": "Canada", "United States": "États-Unis"}


def translate_country(country: str) -> str:
    return _COUNTRY_FR.get(country, country) if current_lang() == "FR" else country


_KRI_NAME_FR = {
    "pct_tier1_overdue": "% de fournisseurs de palier 1 en retard d'évaluation",
    "pct_expired_evidence": "% de fournisseurs de palier 1/2 avec pièces justificatives expirées",
    "max_concentration_pct": "Concentration maximale par pays/fournisseur unique (% des dépenses de palier 1)",
    "pct_overdue_findings": "% de constats ouverts dépassant la date cible de correction",
    "high_critical_vendor_count": "Fournisseurs à risque résiduel élevé/critique (nombre)",
}


def translate_kri_name(kri_key: str, fallback_name: str) -> str:
    if current_lang() == "FR":
        return _KRI_NAME_FR.get(kri_key, fallback_name)
    return fallback_name


def translate_tier(tier: str) -> str:
    return _TIER_FR.get(tier, tier) if current_lang() == "FR" else tier


def translate_risk_label(label: str) -> str:
    return _RISK_LABEL_FR.get(label, label) if current_lang() == "FR" else label


def translate_status(status: str) -> str:
    return _STATUS_FR.get(status, status) if current_lang() == "FR" else status


def translate_domain(domain_key: str) -> str:
    """Takes the raw snake_case domain key (e.g. 'business_continuity'), not the formatted English label."""
    if current_lang() == "FR":
        return _DOMAIN_FR.get(domain_key, domain_key)
    return domain_key.replace("_", " ").title()


def translate_cadence(cadence_label: str) -> str:
    return _CADENCE_FR.get(cadence_label, cadence_label) if current_lang() == "FR" else cadence_label


# ---------------------------------------------------------------------------
# UI chrome translation dictionary
# ---------------------------------------------------------------------------

TRANSLATIONS = {
    "en": {
        # App frame
        "header_title": "TPRM Dashboard",
        "header_subtitle": "Third-Party Risk Management",
        "lang_label": "Language / Langue",
        "nav_overview": "Overview",
        "nav_inventory": "Vendor Inventory",
        "nav_profile": "Vendor Profile",
        "nav_kri": "KRI Monitoring",
        "nav_concentration": "Concentration Risk",
        "nav_about": "About This Engine",
        "footer": "Realized by Samari Gbian",

        # Overview
        "overview_title": "Portfolio Overview",
        "metric_active_vendors": "Active Vendors",
        "metric_tier1": "Tier 1 Vendors",
        "metric_high_critical": "High / Critical Residual",
        "metric_escalated": "Escalated (single-domain override)",
        "distribution_subheader": "Residual Risk Distribution",
        "yaxis_vendors": "Vendors",
        "watchlist_subheader": "Vendors Needing Attention",
        "watchlist_empty": "No vendors currently at High or Critical residual risk.",
        "col_vendor": "Vendor",
        "col_category": "Category",
        "col_residual": "Residual Risk",
        "col_escalated": "Escalated",
        "yes": "Yes",
        "no": "No",
        "overview_footer_caption": "Use the menu above to drill into vendor inventory, individual vendor profiles, KRI trends, and concentration risk.",
        "click_row_hint": "Click a row to open that vendor's full profile.",
        "as_of_label": "Data as of",
        "footer_built_with": "Built with Streamlit, DuckDB, and Plotly.",

        # Vendor Inventory
        "inventory_title": "Vendor Inventory & Tiering",
        "filter_tier": "Tier",
        "filter_category": "Category",
        "filter_status": "Status",
        "vendor_count_caption": "{n} vendors",
        "col_country": "Country",
        "col_tier": "Tier",
        "col_cadence": "Reassessment Cadence",
        "col_spend": "Annual Spend (CAD)",
        "col_owner": "Owner",
        "sorting_note": "Click any column header to sort.",

        # Vendor Profile
        "profile_title": "Vendor Risk Profile",
        "select_vendor": "Select a vendor",
        "metric_category": "Category",
        "metric_country": "Country",
        "metric_status": "Status",
        "no_assessments": "No assessments on file for this vendor yet.",
        "radar_subheader": "Domain Residual Risk",
        "radar_incomplete": "This assessment doesn't have a complete set of domain scores.",
        "radar_caption": "1 = Very Low residual risk, 5 = Critical. One spoke per domain.",
        "domain_detail_subheader": "Domain Detail",
        "col_domain": "Domain",
        "col_exposure": "Exposure",
        "col_control": "Control",
        "history_subheader": "Assessment History",
        "col_date": "Date",
        "col_type": "Type",
        "col_assessor": "Assessor",
        "col_next_due": "Next Due",
        "col_status": "Status",
        "evidence_subheader": "Supporting Evidence (latest assessment)",
        "evidence_incomplete": "No evidence to show -- incomplete assessment.",
        "evidence_empty": "No evidence items on file for this assessment.",
        "col_evidence": "Evidence",
        "col_issued": "Issued",
        "col_expires": "Expires",
        "findings_subheader": "Findings",
        "findings_empty": "No findings raised for this assessment.",
        "col_severity": "Severity",
        "col_target_date": "Target Date",
        "col_description": "Description",
        "owner_caption": "Owner is the vendor relationship owner accountable for chasing remediation -- the vendor itself performs the actual technical/operational fix.",
        "diagram_input": "Exposure +<br>Control",
        "diagram_matrix": "Matrix<br>Lookup",
        "diagram_residual": "Domain<br>Residual",
        "diagram_weighted": "Weighted<br>Average",
        "diagram_escalation": "Escalation<br>Check",
        "diagram_overall": "Overall<br>Score",

        # KRI Monitoring
        "kri_title": "KRI Monitoring",
        "kri_threshold_subheader": "Threshold-Based KRIs (% of portfolio)",
        "kri_threshold_help": "Each KRI has a policy threshold set in advance: Green = within tolerance, Amber = watch, "
                               "Red = breach. The dotted lines on each chart mark those same Amber/Red thresholds. "
                               "The five prior monthly points are a simplified random-walk backfill for trend "
                               "visualization, not a true historical reconstruction.",
        "kri_amber_if": "Amber if >",
        "kri_red_if": "Red if >",
        "kri_amber_annotation": "Amber threshold",
        "kri_red_annotation": "Red threshold",
        "kri_status_label": "Status",
        "kri_momentum_subheader": "Momentum-Based KRI (vendor count)",
        "kri_momentum_caption": "This one isn't a %-of-portfolio gauge — it's a raw count, and the rule is about how fast "
                                 "it's moving, not its absolute level: Amber if it rises by more than 2 vendors "
                                 "month-over-month, Red if it rises by more than 5, or if any vendor is currently Critical.",
        "kri_metric_label": "Vendors at High/Critical Residual",
        "kri_critical_note": "At least one vendor is currently at Critical residual risk.",
        "yaxis_pct": "%",
        "yaxis_vendor_count": "Vendor count",
        "kri_concentration_currently": "currently",

        # Concentration Risk
        "concentration_title": "Concentration & Emerging Risk",
        "by_country_subheader": "Tier 1 Spend Concentration by Country",
        "by_country_caption": "Each bar is its own color and labeled directly with its dollar value and share of Tier 1 spend.",
        "no_tier1_to_chart": "No Tier 1 vendors to chart.",
        "top_country_caption": "Top country ({country}) represents {pct}% of Tier 1 spend.",
        "by_category_subheader": "Tier 1 Spend Concentration by Service Category",
        "yaxis_spend": "Annual Spend (CAD)",
        "escalated_subheader": "Vendors Flagged by the Escalation Rule",
        "escalated_caption": "Any vendor with a single Critical domain, regardless of weighted average — see scoring engine.",
        "escalated_empty": "No vendors currently escalated by the single-critical-domain override.",
    },
    "fr": {
        # App frame
        "header_title": "Tableau de bord TPRM",
        "header_subtitle": "Gestion des risques liés aux tiers",
        "lang_label": "Language / Langue",
        "nav_overview": "Vue d'ensemble",
        "nav_inventory": "Inventaire des fournisseurs",
        "nav_profile": "Profil du fournisseur",
        "nav_kri": "Suivi des ICR",
        "nav_concentration": "Risque de concentration",
        "nav_about": "À propos de cet outil",
        "footer": "Réalisé par Samari Gbian",

        # Overview
        "overview_title": "Aperçu du portefeuille",
        "metric_active_vendors": "Fournisseurs actifs",
        "metric_tier1": "Fournisseurs de palier 1",
        "metric_high_critical": "Risque résiduel élevé/critique",
        "metric_escalated": "Escaladés (dérogation à domaine unique)",
        "distribution_subheader": "Répartition du risque résiduel",
        "yaxis_vendors": "Fournisseurs",
        "watchlist_subheader": "Fournisseurs nécessitant une attention",
        "watchlist_empty": "Aucun fournisseur n'est actuellement à risque résiduel élevé ou critique.",
        "col_vendor": "Fournisseur",
        "col_category": "Catégorie",
        "col_residual": "Risque résiduel",
        "col_escalated": "Escaladé",
        "yes": "Oui",
        "no": "Non",
        "overview_footer_caption": "Utilisez le menu ci-dessus pour explorer l'inventaire des fournisseurs, les profils individuels, les tendances des ICR et le risque de concentration.",
        "click_row_hint": "Cliquez sur une ligne pour ouvrir le profil complet de ce fournisseur.",
        "as_of_label": "Données en date du",
        "footer_built_with": "Réalisé avec Streamlit, DuckDB et Plotly.",

        # Vendor Inventory
        "inventory_title": "Inventaire des fournisseurs et paliers",
        "filter_tier": "Palier",
        "filter_category": "Catégorie",
        "filter_status": "Statut",
        "vendor_count_caption": "{n} fournisseurs",
        "col_country": "Pays",
        "col_tier": "Palier",
        "col_cadence": "Fréquence de réévaluation",
        "col_spend": "Dépenses annuelles (CAD)",
        "col_owner": "Responsable",
        "sorting_note": "Cliquez sur l'en-tête d'une colonne pour trier.",

        # Vendor Profile
        "profile_title": "Profil de risque du fournisseur",
        "select_vendor": "Sélectionner un fournisseur",
        "metric_category": "Catégorie",
        "metric_country": "Pays",
        "metric_status": "Statut",
        "no_assessments": "Aucune évaluation au dossier pour ce fournisseur pour le moment.",
        "radar_subheader": "Risque résiduel par domaine",
        "radar_incomplete": "Cette évaluation ne comporte pas un ensemble complet de scores par domaine.",
        "radar_caption": "1 = Risque résiduel très faible, 5 = Critique. Un axe par domaine.",
        "domain_detail_subheader": "Détail par domaine",
        "col_domain": "Domaine",
        "col_exposure": "Exposition",
        "col_control": "Contrôle",
        "history_subheader": "Historique des évaluations",
        "col_date": "Date",
        "col_type": "Type",
        "col_assessor": "Évaluateur",
        "col_next_due": "Prochaine échéance",
        "col_status": "Statut",
        "evidence_subheader": "Pièces justificatives (dernière évaluation)",
        "evidence_incomplete": "Aucune pièce justificative à afficher -- évaluation incomplète.",
        "evidence_empty": "Aucune pièce justificative au dossier pour cette évaluation.",
        "col_evidence": "Pièce justificative",
        "col_issued": "Émise",
        "col_expires": "Expire",
        "findings_subheader": "Constats",
        "findings_empty": "Aucun constat soulevé pour cette évaluation.",
        "col_severity": "Gravité",
        "col_target_date": "Date cible",
        "col_description": "Description",
        "owner_caption": "Le responsable est le gestionnaire de la relation avec le fournisseur, chargé de faire avancer la remédiation -- le fournisseur lui-même effectue la correction technique ou opérationnelle.",
        "diagram_input": "Exposition +<br>Contrôle",
        "diagram_matrix": "Table de<br>référence",
        "diagram_residual": "Résiduel<br>par domaine",
        "diagram_weighted": "Moyenne<br>pondérée",
        "diagram_escalation": "Vérification<br>d'escalade",
        "diagram_overall": "Score<br>global",

        # KRI Monitoring
        "kri_title": "Suivi des indicateurs clés de risque (ICR)",
        "kri_threshold_subheader": "ICR à seuil (% du portefeuille)",
        "kri_threshold_help": "Chaque ICR a un seuil de politique établi à l'avance : Vert = dans la tolérance, "
                               "Ambre = à surveiller, Rouge = dépassement. Les lignes pointillées sur chaque "
                               "graphique marquent ces mêmes seuils ambre/rouge. Les cinq points mensuels "
                               "antérieurs proviennent d'une simulation simplifiée, et non d'une reconstitution "
                               "historique réelle.",
        "kri_amber_if": "Ambre si >",
        "kri_red_if": "Rouge si >",
        "kri_amber_annotation": "Seuil ambre",
        "kri_red_annotation": "Seuil rouge",
        "kri_status_label": "Statut",
        "kri_momentum_subheader": "ICR de tendance (nombre de fournisseurs)",
        "kri_momentum_caption": "Celui-ci n'est pas un indicateur en % du portefeuille — c'est un nombre brut, et la règle porte sur la "
                                 "vitesse de variation, pas sur son niveau absolu : Ambre s'il augmente de plus de 2 fournisseurs "
                                 "d'un mois à l'autre, Rouge s'il augmente de plus de 5, ou si un fournisseur est actuellement Critique.",
        "kri_metric_label": "Fournisseurs à risque résiduel élevé/critique",
        "kri_critical_note": "Au moins un fournisseur est actuellement à risque résiduel Critique.",
        "yaxis_pct": "%",
        "yaxis_vendor_count": "Nombre de fournisseurs",
        "kri_concentration_currently": "actuellement",

        # Concentration Risk
        "concentration_title": "Concentration et risques émergents",
        "by_country_subheader": "Concentration des dépenses de palier 1 par pays",
        "by_country_caption": "Chaque barre a sa propre couleur et est étiquetée directement avec sa valeur en dollars et sa part des dépenses de palier 1.",
        "no_tier1_to_chart": "Aucun fournisseur de palier 1 à représenter.",
        "top_country_caption": "Le pays principal ({country}) représente {pct} % des dépenses de palier 1.",
        "by_category_subheader": "Concentration des dépenses de palier 1 par catégorie de service",
        "yaxis_spend": "Dépenses annuelles (CAD)",
        "escalated_subheader": "Fournisseurs signalés par la règle d'escalade",
        "escalated_caption": "Tout fournisseur ayant un seul domaine Critique, peu importe la moyenne pondérée — voir le moteur de scoring.",
        "escalated_empty": "Aucun fournisseur n'est actuellement escaladé par la dérogation à domaine critique unique.",
    },
}


def _check_translation_completeness():
    """Dev-time sanity check: every English key must have a French counterpart."""
    missing = set(TRANSLATIONS["en"]) - set(TRANSLATIONS["fr"])
    extra = set(TRANSLATIONS["fr"]) - set(TRANSLATIONS["en"])
    return missing, extra
