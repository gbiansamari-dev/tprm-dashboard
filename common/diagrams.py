"""
diagrams.py
-----------
Small Plotly-based flow diagrams for the About page. Built with shapes +
annotations rather than a separate graphing library (e.g. graphviz) so it
stays visually consistent with every other chart in the app and adds no
new dependency.
"""

import plotly.graph_objects as go

from common.chart_theme import NAVY, INK, themed_layout


def scoring_flow_diagram(labels: list[str], critical_steps: tuple[int, ...] = (4,)) -> go.Figure:
    """
    A horizontal box-and-arrow flow diagram. `labels` is a list of box texts
    (HTML allowed, e.g. '<br>' for line breaks). `critical_steps` marks which
    box indices get a highlighted (red-tinted) border -- used to draw the eye
    to the escalation-check step.
    """
    n = len(labels)
    box_width = 0.8 / n
    gap = 0.2 / max(n - 1, 1)
    box_height = 0.5

    fig = go.Figure()

    for i, label in enumerate(labels):
        x0 = i * (box_width + gap)
        x1 = x0 + box_width
        is_critical = i in critical_steps
        fig.add_shape(
            type="rect",
            x0=x0, x1=x1, y0=0.25, y1=0.75,
            line=dict(color="#9B2C2C" if is_critical else NAVY, width=2),
            fillcolor="rgba(155,44,44,0.10)" if is_critical else "rgba(46,111,110,0.12)",
        )
        fig.add_annotation(
            x=(x0 + x1) / 2, y=0.5, text=label, showarrow=False,
            font=dict(size=12, color=INK), align="center",
        )
        if i < n - 1:
            next_x0 = (i + 1) * (box_width + gap)
            fig.add_annotation(
                x=next_x0 - 0.01, y=0.5,
                ax=x1 + 0.01, ay=0.5,
                xref="x", yref="y", axref="x", ayref="y",
                showarrow=True, arrowhead=2, arrowsize=1.2, arrowwidth=2, arrowcolor=NAVY,
                text="",
            )

    fig.update_xaxes(visible=False, range=[-0.02, 1.02])
    fig.update_yaxes(visible=False, range=[0, 1])
    fig.update_layout(**themed_layout(height=160, margin=dict(l=10, r=10, t=10, b=10), showlegend=False))
    return fig
