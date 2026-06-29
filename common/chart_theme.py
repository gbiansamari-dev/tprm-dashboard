"""
chart_theme.py
--------------
Shared Plotly/UI styling so every chart and status indicator across the app
matches the same theme. Pure dicts/lists only -- no plotly or streamlit
import needed here, so this stays testable without either installed.

Note: the accent color is teal, not brass/gold. Brass was deliberately
dropped after a (legitimate) concern that it read too close to a literal
"Gold Leaf"-style gold palette -- not a coincidence worth risking.
"""

NAVY = "#102A43"
NAVY_LIGHT = "#1E3A5F"
CANVAS = "#F4F2EC"
TEAL = "#2E6F6E"
TEAL_LIGHT = "#6FA8A6"
INK = "#1A1A1A"
MUTED = "#5B6B79"

# Semantic risk-severity colors -- muted, sophisticated tones rather than
# bright traffic-light primaries, but still a clear green -> red gradient
# so the severity reads instantly. Avoids any gold/amber hue specifically.
RISK_LABEL_ORDER = ["Very Low", "Low", "Medium", "High", "Critical"]
RISK_LABEL_COLORS = {
    "Very Low": "#3F6B4F",
    "Low": "#7A9A6F",
    "Medium": "#C17817",
    "High": "#B5532C",
    "Critical": "#9B2C2C",
}

# Maps our internal status names to st.badge()'s built-in color keywords --
# no custom HTML, no colored circles/emoji, just the native badge widget.
STATUS_BADGE_COLOR = {"Green": "green", "Amber": "orange", "Red": "red"}
STATUS_COLORS = {"Green": "#3F6B4F", "Amber": "#C17817", "Red": "#9B2C2C"}

# Qualitative palette for categorical bar/pie charts (countries, categories, etc.)
CATEGORICAL_PALETTE = [NAVY, TEAL, MUTED, "#7A9A6F", "#9B2C2C", "#B5532C", NAVY_LIGHT, TEAL_LIGHT]


def themed_layout(**overrides) -> dict:
    """Base Plotly layout dict matching the app's canvas/font -- pass to fig.update_layout(**themed_layout(...))."""
    layout = dict(
        paper_bgcolor=CANVAS,
        plot_bgcolor="#FFFFFF",
        font=dict(family="Inter, sans-serif", color=INK, size=12),
    )
    layout.update(overrides)
    return layout
