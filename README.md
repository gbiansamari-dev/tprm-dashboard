# TPRM Dashboard — Full Build, Bilingual, + Professional Polish Round 3

**Status: data, scoring, all 6 screens, bilingual EN/FR, and a round of
add/remove/refine changes from an honest design review are complete.**

## 9 files this round

`app.py`, `common/i18n.py`, `common/diagrams.py` (new), and 6 files in `screens/`.

## What changed — organized by add / remove / change

**Added:**
- **Click-through navigation.** Click a vendor row on the Overview watchlist
  or the Concentration Risk escalated list, and it jumps straight to that
  vendor's pre-loaded profile — no more manually reselecting from the
  dropdown. Verified end-to-end in a test harness: row click → session
  state → page switch → correct vendor pre-selected.
- **A flow diagram on the About page** (in the scoring-calculation section):
  Exposure+Control → Matrix Lookup → Domain Residual → Weighted Average →
  Escalation Check → Overall Score, with the escalation step visually
  highlighted. Built with Plotly shapes/annotations to match the app's
  existing chart theme — no new dependency.
- **An "as of [date]" timestamp** on the Overview screen, so it's unambiguous
  this is a fixed snapshot, not live data.

**Removed:**
- The "Click any column header to sort" caption on Vendor Inventory.
- The always-visible KRI legend text and the repeated "each bar is its own
  color..." caption on Concentration Risk — both moved into `help=`
  tooltips on the relevant subheaders (hover the small ⓘ icon), so the
  explanation is available without permanently occupying space.

**Changed:**
- **Consistent card boxing** — every major section across every screen now
  uses the same bordered-container treatment KRI Monitoring already had,
  instead of only some screens being "boxed."
- **Footer redesigned** to bookend the header — a navy top-border band
  instead of plain gray caption text.

## How to run it

```bash
streamlit run app.py
```

## Honest note on testing

Same rigor as the bilingual pass: I stubbed Streamlit, Plotly, and DuckDB
and *executed* every screen's real code in both languages — including a
targeted test that simulates an actual row click and confirms the full
chain (selection → session state → page switch → correct vendor
pre-selected) works, not just that the code compiles. All passed against
your real generated dataset.

What I still can't verify: how the cards/diagram/tooltips actually look
and feel — spacing, whether the diagram is legible at the rendered size,
whether the click-through feels natural rather than surprising. Tell me
what you see.





## What's deliberately NOT done yet

- No AI Assist screen (stretch goal, dropped for time)
- No deployment to Streamlit Community Cloud / GitHub yet
- KRI history backfill is still a simplified random walk, not true historical reconstruction



