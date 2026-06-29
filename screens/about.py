"""
screens/about.py — About This Engine
"""
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from common.i18n import current_lang, tr  # noqa: E402
from common.diagrams import scoring_flow_diagram  # noqa: E402

lang = current_lang()

if lang == "FR":
    st.title("À propos de cet outil")
    st.caption("Ce qu'est ce tableau de bord, à quoi il sert, et comment chaque chiffre y est calculé, exactement.")

    st.markdown("""
Il s'agit d'un tableau de bord de **gestion des risques liés aux tiers (TPRM)**, réalisé comme
pièce de portfolio pour le poste d'analyste en risque opérationnel à la Banque du Canada. La GRT
consiste à surveiller les fournisseurs sur lesquels une institution financière s'appuie, puisque
les organismes de réglementation (et les bonnes pratiques) tiennent l'institution responsable des
risques introduits par ses fournisseurs, et non seulement des risques internes.

Le moteur suit 30 fournisseurs synthétiques dans le cadre d'une opération de gestion de patrimoine,
évalue chacun selon 6 domaines de risque, et présente les résultats à travers 5 écrans.
""")

    sections = [
        (
            "Le modèle de données — six tables, et pourquoi les scores ne sont pas stockés",
            ":material/table_chart:",
            """
| Table | Contenu |
|---|---|
| `vendors` | Inventaire principal — nom, catégorie, pays, criticité, sensibilité des données, dépenses |
| `assessments` | Une ligne par événement d'évaluation — un fournisseur peut en avoir plusieurs au fil du temps |
| `domain_scores` | Deux nombres bruts par domaine et par évaluation : **Exposition** et **Contrôle** |
| `evidence` | Pièces justificatives (rapports SOC 2, états financiers, etc.), chacune avec une date d'expiration |
| `findings` | Lacunes relevées lors d'une évaluation, avec une date cible de correction et un responsable |
| `kris` | Instantanés chronologiques des 5 indicateurs d'alerte précoce au niveau du portefeuille |

**Le choix de conception délibéré :** rien dans cette base de données n'est un « score de risque »
précalculé. `domain_scores` ne stocke que les deux intrants bruts qu'un évaluateur jugerait. Chaque
score affiché dans cette application — le graphique radar, l'étiquette de risque résiduel, les
cartes d'indicateurs — est calculé en direct, à chaque chargement de la page, à partir de ces
nombres bruts. Rien n'est codé en dur.
""",
        ),
        (
            "Paliers des fournisseurs — comment les paliers 1/2/3 sont attribués",
            ":material/layers:",
            """
L'attribution du palier est entièrement automatique — personne ne la fixe manuellement, et elle
n'est jamais stockée comme une étiquette fixe. Elle est recalculée à partir de deux faits
statiques sur le fournisseur, à chaque chargement de la page :

| Facteur | Points |
|---|---|
| Criticité : Critique / Importante / Standard | 3 / 2 / 1 |
| Sensibilité des données : Critique / Élevée / Moyenne / Faible | 3 / 2 / 1 / 0 |

Les deux scores s'additionnent, et le total détermine le palier ainsi que la fréquence de
réévaluation du fournisseur :

| Total | Palier | Fréquence de réévaluation |
|---|---|---|
| 5–6 | **Palier 1** | Annuelle |
| 3–4 | **Palier 2** | Tous les 2 ans |
| 0–2 | **Palier 3** | Au besoin / allégée |
""",
        ),
        (
            "Exposition vs Contrôle — et à quoi ressemble vraiment un « mauvais » résultat par domaine",
            ":material/compare_arrows:",
            """
Chaque fournisseur est noté selon 6 domaines. Chaque domaine reçoit deux cotes distinctes de 1 à 5 :

- **Exposition** — à quel point cela pourrait-il réalistement mal tourner? Plus élevé = pire.
- **Contrôle** — à quel point sommes-nous protégés contre cela? Plus élevé = mieux.

Une table de référence (et non une formule) convertit la paire Exposition/Contrôle en un seul
score **Résiduel** — une exposition élevée combinée à un contrôle faible est mauvais signe, et une
exposition faible combinée à un contrôle solide est bon signe.

Concrètement, voici à quoi ressemble une *exposition élevée* dans chaque domaine, et pourquoi
c'est grave :

| Domaine | Une exposition élevée ressemble à | Pourquoi c'est grave |
|---|---|---|
| **Santé financière** | Plateforme unique de garde/compensation en difficulté de trésorerie | Les opérations et règlements pourraient s'arrêter du jour au lendemain — aucun remplacement rapide n'existe |
| **Cybersécurité** | Fournisseur KYC/AML détenant les documents d'identité complets des clients | Une brèche divulgue les données d'identité de milliers de clients — amendes, atteinte à la réputation |
| **Concentration** | Tout repose sur un seul fournisseur infonuagique, sans solution de secours | Une seule panne paralyse l'ensemble des opérations d'un coup |
| **Géographique** | Les serveurs du fournisseur sont soumis à des lois gouvernementales agressives d'accès aux données | Un changement politique peut compromettre les données des clients, sans aucune faille dans les contrôles propres du fournisseur |
| **Continuité des activités** | Le système de gestion de portefeuille tombe en panne en pleine journée de transaction | Les conseillers ne peuvent plus transiger — les marchés ne s'arrêtent pas pour une panne |
| **Conformité** | Un outil externe de filtrage AML laisse passer une personne sanctionnée | Cela devient une violation réglementaire pour vous, pas seulement pour le fournisseur |

Et à quoi ressemble un *contrôle solide* (en prenant la cybersécurité comme exemple) : rapport
SOC 2 à jour au dossier, authentification multifactorielle appliquée, chiffrement des données au
repos et en transit, test d'intrusion récent. Contrôle faible : rien de tout cela, dernière
révision de sécurité datant de plusieurs années.
""",
        ),
        (
            "Comment le score global est calculé — pondérations et règle d'escalade",
            ":material/calculate:",
            """
Les 6 scores résiduels par domaine sont combinés en un seul score global à l'aide d'une moyenne
pondérée :

```
score_brut = (cyber × 0,25) + (santé_financière × 0,20) + (concentration × 0,15)
           + (continuité_activités × 0,15) + (conformité × 0,15) + (géographique × 0,10)
```

**Divulgation honnête :** cette pondération *n'est pas* une norme sectorielle reconnue — il n'en
existe pas à reproduire. Des cadres comme la ligne directrice B-10 du BSIF (qui régit réellement
la GRT pour les institutions fédérales canadiennes) sont fondés sur des principes, et non sur des
formules; ils indiquent *quoi* évaluer, mais pas quel poids numérique attribuer à chaque domaine.
Chaque institution réelle établit et défend ses propres pondérations. Ces chiffres précis relèvent
d'un jugement défendable, et non d'un résultat empirique.

**La règle d'escalade (la partie que je défendrais avec le plus de confiance) :**
```
si un seul domaine a un résiduel == 5 (Critique) :
    global = max(global, 4)   # plancher à Élevé, peu importe la moyenne pondérée
```
Raisonnement : une seule lacune critique constitue le véritable point de défaillance. Elle ne
devrait pas être diluée par cinq autres domaines qui semblent en ordre — le risque ne s'additionne
pas en moyenne de cette façon.
""",
        ),
        (
            "Les 5 ICR — ce que signifie chacun et comment il est mesuré",
            ":material/monitoring:",
            """
Un ICR (« indicateur clé de risque ») est une jauge d'alerte précoce — comme un témoin de
vérification moteur. Chacun a un seuil établi à l'avance : Vert = correct, Ambre = à surveiller,
Rouge = dépassement.

**4 sont des jauges en pourcentage du portefeuille :**

| ICR | Ce qu'il mesure réellement |
|---|---|
| % de fournisseurs de palier 1 en retard | Parmi vos fournisseurs les plus critiques, combien ont dépassé leur date de réévaluation prévue |
| % de palier 1/2 avec pièces justificatives expirées | Combien ont au moins une pièce justificative (p. ex. un rapport SOC 2) dont la date d'expiration est passée — limité aux paliers 1/2 seulement, puisque le cycle de révision pluriannuel du palier 3 ferait toujours paraître cet indicateur mauvais, indépendamment de la qualité réelle des contrôles |
| Concentration maximale par pays | Additionner les dépenses annuelles de tous les fournisseurs de palier 1, regrouper par pays, et prendre la part du pays le plus important sur ce total — limité au palier 1, car la concentration n'importe systémiquement que lorsqu'elle est concentrée parmi vos fournisseurs les plus critiques |
| % de constats en retard | Parmi les éléments correctifs encore ouverts, combien ont dépassé leur date cible de correction |

**1 est une jauge de tendance, pas un pourcentage** — le nombre de fournisseurs à risque résiduel
élevé/critique. Sa règle porte sur la vitesse de variation d'un mois à l'autre (Ambre après +2,
Rouge après +5, ou tout fournisseur nouvellement Critique), et non sur son niveau absolu — c'est
pourquoi il a son propre type de graphique plutôt que le format à seuils utilisé pour les quatre
autres.
""",
        ),
        (
            "Constats et responsabilité",
            ":material/assignment_ind:",
            """
Un **constat** est une lacune précise relevée lors d'une évaluation — par exemple, *« Le rapport
SOC 2 de Refinitiv World-Check a expiré il y a 4 mois et n'a pas été renouvelé. »* Chacun reçoit
une gravité, une date cible de correction, et un statut (Ouvert / En cours / Corrigé).

**Qui en est responsable :** le champ `assigned_to` contient le *responsable de la relation* avec
le fournisseur — la personne interne qui gère cette relation. En pratique, cette personne doit
faire avancer la correction; le fournisseur lui-même effectue la correction technique ou
opérationnelle réelle.
""",
        ),
        (
            "Simplifications connues — ce qui n'est honnêtement pas réel",
            ":material/report_problem:",
            """
- **Historique de tendance des ICR** — les 5 points mensuels antérieurs sur chaque graphique de
  tendance proviennent d'une marche aléatoire simplifiée, simulée à partir de la valeur réelle
  calculée aujourd'hui. Ils ne constituent pas une reconstitution de l'état historique réel.
- **Aucun écran d'assistance IA** — prévu comme 6e écran optionnel, retiré pour respecter
  l'échéance de candidature.
- **Pondération des domaines** — un jugement défendable, et non une norme réglementaire ou
  sectorielle (voir la section sur le calcul des scores ci-dessus).
- **Toutes les données sont synthétiques** — les noms de fournisseurs sont ceux d'entreprises/
  produits réels (pour le réalisme), mais chaque évaluation, cote et constat est généré, et ne
  reflète pas le rendement réel des fournisseurs.
""",
        ),
    ]

else:
    st.title("About This Engine")
    st.caption("What this dashboard is, what it's for, and exactly how every number on it gets calculated.")

    st.markdown("""
This is a **Third-Party Risk Management (TPRM)** dashboard, built as a portfolio piece for the
Bank of Canada Operational Risk Analyst role. TPRM is the practice of monitoring the vendors a
financial institution relies on, since regulators (and good practice) hold the institution
accountable for risk introduced by its vendors, not just risk inside its own walls.

The engine tracks 30 synthetic vendors across a wealth-management operation, scores each one
across 6 risk domains, and surfaces the results through 5 screens.
""")

    sections = [
        (
            "The Data Model — six tables, and why scores aren't stored",
            ":material/table_chart:",
            """
| Table | What it holds |
|---|---|
| `vendors` | Master inventory — name, category, country, criticality, data sensitivity, spend |
| `assessments` | One row per review event — a vendor can have many over time |
| `domain_scores` | Two raw numbers per domain per assessment: **Exposure** and **Control** |
| `evidence` | Supporting documents (SOC 2 reports, financials, etc.), each with an expiry date |
| `findings` | Gaps identified during an assessment, with a target fix date and an owner |
| `kris` | Time-series snapshots of the 5 portfolio-level early-warning gauges |

**The deliberate design choice:** nothing in this database is a pre-calculated "risk score."
`domain_scores` only ever stores the two raw inputs an assessor would judge. Every score you
see anywhere in this app — the radar chart, the residual risk label, the KPI cards — is
calculated live, every time the page loads, from those raw numbers. Nothing is hard-coded.
""",
        ),
        (
            "Vendor Tiering — how Tier 1/2/3 gets assigned",
            ":material/layers:",
            """
Tiering is fully automatic — nobody sets it by hand, and it's never stored as a fixed label.
It's recalculated from two static facts about the vendor every time the page loads:

| Factor | Points |
|---|---|
| Criticality: Critical / Important / Standard | 3 / 2 / 1 |
| Data sensitivity: Critical / High / Medium / Low | 3 / 2 / 1 / 0 |

The two scores add up, and the total decides the tier and how often that vendor gets reassessed:

| Total | Tier | Reassessment cadence |
|---|---|---|
| 5–6 | **Tier 1** | Annual |
| 3–4 | **Tier 2** | Every 2 years |
| 0–2 | **Tier 3** | Ad hoc / light touch |
""",
        ),
        (
            "Exposure vs. Control — and what 'bad' actually looks like per domain",
            ":material/compare_arrows:",
            """
Every vendor gets rated across 6 domains. Each domain gets two separate 1–5 ratings:

- **Exposure** — how bad could this realistically get? Higher = worse.
- **Control** — how well-protected are we against that? Higher = better.

A lookup table (not a formula) converts the Exposure/Control pair into one **Residual** score —
high exposure + weak control is bad, low exposure + strong control is good.

Concretely, here's what *high exposure* looks like in each domain, and why it's severe:

| Domain | High exposure looks like | Why it's severe |
|---|---|---|
| **Financial Health** | Sole custody/clearing platform with cash flow trouble | Trades and settlements could stop overnight — no quick replacement exists |
| **Cybersecurity** | KYC/AML vendor holding full client ID documents | A breach leaks identity data for thousands of clients — fines, reputational damage |
| **Concentration** | Everything sits on one cloud provider, no backup | One outage takes the *entire* operation down at once |
| **Geographic** | Vendor's servers sit under aggressive government data-access laws | A political shift can compromise client data with no fault in the vendor's own controls |
| **Business Continuity** | Portfolio management system goes down mid-trading-day | Advisors can't trade — markets don't pause for an outage |
| **Compliance** | An outsourced AML screener misses a sanctioned individual | That becomes *your* regulatory violation, not just the vendor's |

And what *strong control* looks like (using Cyber as the example): current SOC 2 report on file,
MFA enforced, encryption at rest/in transit, a recent penetration test. Weak control: none of
that, last security review was years ago.
""",
        ),
        (
            "How the Overall Score Is Calculated — weights and the escalation rule",
            ":material/calculate:",
            """
The 6 domain residual scores get blended into one overall score using a weighted average:

```
overall_raw = (cyber × 0.25) + (financial_health × 0.20) + (concentration × 0.15)
            + (business_continuity × 0.15) + (compliance × 0.15) + (geographic × 0.10)
```

**Honest disclosure:** this weighting is *not* a named industry standard — there isn't one to
copy from. Frameworks like OSFI Guideline B-10 (which actually governs TPRM for Canadian
federally regulated institutions) are principles-based, not formulaic; they tell you *what* to
assess, not what numeric weight to assign each domain. Every real institution sets and defends
its own weights. These specific numbers are a defensible judgment call, not an empirical result.

**The escalation rule (the part I'd defend most confidently):**
```
if any single domain residual == 5 (Critical):
    overall = max(overall, 4)   # floor at High, regardless of the weighted average
```
Reasoning: a single critical gap is the actual failure point. It shouldn't get diluted away by
five other domains looking fine — risk doesn't average out that way.
""",
        ),
        (
            "The 5 KRIs — what each one means and how it's measured",
            ":material/monitoring:",
            """
A KRI ("Key Risk Indicator") is an early-warning gauge — like a check-engine light. Each has a
threshold set in advance: Green = fine, Amber = watch, Red = breach.

**4 are percentage-of-portfolio gauges:**

| KRI | What it actually measures |
|---|---|
| % Tier 1 vendors overdue | Of your most critical vendors, how many are past their scheduled reassessment date |
| % Tier 1/2 with expired evidence | How many have at least one supporting document (e.g. a SOC 2 report) past its expiry date — scoped to Tier 1/2 only, since Tier 3's multi-year review cycle would make this metric *always* look bad regardless of actual control quality |
| Top single-country concentration | Add up annual spend across all Tier 1 vendors, group by country, take the largest single country's share of that total — scoped to Tier 1 because concentration only matters systemically when it's concentrated among your *most critical* vendors |
| % overdue findings | Of the fix-it items still open, how many are past their target fix date |

**1 is a momentum gauge, not a percentage** — vendor count at High/Critical residual. Its rule
is about how fast it's *changing* month-over-month (Amber past +2, Red past +5, or any vendor
newly Critical), not its absolute level — which is why it gets its own chart type instead of
the threshold-line format used for the other four.
""",
        ),
        (
            "Findings & Ownership",
            ":material/assignment_ind:",
            """
A **finding** is a specific gap identified during an assessment — e.g. *"Refinitiv World-Check's
SOC 2 report expired 4 months ago and hasn't been renewed."* Each one gets a severity, a target
fix-by date, and a status (Open / In Progress / Remediated).

**Who's responsible:** the `assigned_to` field holds the vendor's *relationship owner* — the
internal person managing that vendor relationship. In practice, they're accountable for chasing
the fix; the vendor itself performs the actual technical or operational remediation.
""",
        ),
        (
            "Known Simplifications — what's honestly not real",
            ":material/report_problem:",
            """
- **KRI trend history** — the 5 prior monthly points on every trend chart are a simplified
  random walk backfilled from today's real, calculated value. They are not a reconstruction of
  true historical state.
- **No AI Assist screen** — was scoped as an optional 6th screen, dropped to protect the
  application deadline.
- **Domain weighting** — a defensible judgment call, not a regulatory or industry standard (see
  the scoring section above).
- **All data is synthetic** — vendor names are real companies/products (for realism), but every
  assessment, rating, and finding is generated, not actual vendor performance data.
""",
        ),
    ]

DIAGRAM_LABELS = [
    tr("diagram_input"), tr("diagram_matrix"), tr("diagram_residual"),
    tr("diagram_weighted"), tr("diagram_escalation"), tr("diagram_overall"),
]

for title, icon, body in sections:
    with st.expander(title, icon=icon):
        if icon == ":material/calculate:":
            st.plotly_chart(scoring_flow_diagram(DIAGRAM_LABELS, critical_steps=(4,)), use_container_width=True)
        st.markdown(body)
