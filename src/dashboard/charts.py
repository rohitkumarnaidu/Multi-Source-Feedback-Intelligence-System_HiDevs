"""Plotly charts for the dashboard. Pure data -> figure functions (unit-tested).

Editorial style per data-viz best practice (NN/g, Microsoft Power BI
dashboard guidance, ONS chart guidance):
- Quantity encoded by length/position (bars, lines) — never by colour.
- Colour is reserved for meaning, from one muted print-like palette:
  navy = sentiment/primary, slate = neutral bars, sage/brick/warm-grey =
  positive/negative/neutral, brick = critical only.
- No pies/donuts, gradients, shadows or 3D; direct labels, no legends,
  horizontal gridlines only; titles live in page headings.
"""
from __future__ import annotations

import plotly.graph_objects as go

INK = "#1C1917"
NAVY = "#2C4A73"
SLATE = "#4A5A6E"
GRID = "#E7E2D6"
AXIS = "#78716C"
GREEN = "#3E7C59"
BRICK = "#A63A2E"
WARM_GREY = "#C9C2B2"
OCHRE = "#B45309"

_BASE = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(color="#44403C", family="Inter, system-ui, sans-serif", size=12),
    showlegend=False,
)
_MARGIN = dict(t=14, b=28, l=12, r=14)


def sentiment_trend_fig(daily: list[dict]):
    """Single-series trend: average sentiment per day. One message per chart."""
    fig = go.Figure()
    if daily:
        dates = [d["date"] for d in daily]
        scores = [d["avg_score"] for d in daily]
        fig.add_trace(go.Scatter(
            x=dates, y=scores, mode="lines",
            line=dict(color=NAVY, width=2.2),
            fill="tozeroy", fillcolor="rgba(44,74,115,0.06)",
            hovertemplate="%{x|%b %d}<br>Average sentiment: %{y:+.2f}<extra></extra>",
        ))
        fig.add_annotation(
            x=dates[-1], y=scores[-1], text=f"{scores[-1]:+.2f}", xanchor="left",
            font=dict(color=NAVY, size=12, family="Inter, sans-serif"), showarrow=False,
        )
    fig.update_layout(
        **_BASE, height=330, margin=dict(t=14, b=28, l=12, r=40),
        yaxis=dict(title="Average sentiment", range=[-1, 1], tickvals=[-1, -0.5, 0, 0.5, 1],
                   gridcolor=GRID, zeroline=True, zerolinecolor=INK, zerolinewidth=1,
                   tickfont=dict(color=AXIS)),
        xaxis=dict(title=None, tickformat="%b %d", gridcolor="rgba(0,0,0,0)", tickfont=dict(color=AXIS)),
    )
    return fig


def source_fig(by_source: dict):
    """Feedback volume per source — one slate, sorted descending, padded so
    value labels are never clipped at the edge."""
    if not by_source:
        return go.Figure()
    pretty = {"play": "Google Play", "appstore": "App Store", "csv": "CSV survey"}
    ordered = sorted(by_source.items(), key=lambda kv: kv[1]["count"], reverse=True)[::-1]
    max_count = max(v["count"] for _, v in ordered) or 1
    fig = go.Figure(go.Bar(
        x=[v["count"] for _, v in ordered],
        y=[pretty.get(s, s) for s, _ in ordered],
        orientation="h",
        marker=dict(color=SLATE),
        text=[v["count"] for _, v in ordered], textposition="outside",
        textfont=dict(color=INK, size=12),
        hovertemplate="<b>%{y}</b><br>Reviews: %{x}<extra></extra>",
    ))
    fig.update_layout(
        **_BASE, height=92 + 38 * len(ordered), margin=_MARGIN, bargap=0.38,
        xaxis=dict(title="Reviews", range=[0, max_count * 1.18], gridcolor=GRID, tickfont=dict(color=AXIS)),
        yaxis=dict(showgrid=False, tickfont=dict(color=INK)),
    )
    return fig


def sentiment_mix_fig(summary: dict):
    """Composition as one 100% stacked horizontal bar with direct centred
    labels (replaces the donut: lengths compare accurately, angles don't).
    Tiny segments are labelled by hover instead of overflowing text."""
    labels = ["Positive", "Neutral", "Negative"]
    values = [summary.get("pct_positive", 0), summary.get("pct_neutral", 0), summary.get("pct_negative", 0)]
    colors = [GREEN, WARM_GREY, BRICK]
    text_colors = ["#FFFFFF", "#44403C", "#FFFFFF"]
    fig = go.Figure()
    for label, value, color, tcolor in zip(labels, values, colors, text_colors):
        big = value >= 7
        fig.add_bar(
            x=[value], y=["Share of feedback"], orientation="h",
            marker=dict(color=color, line=dict(color="#FAF8F3", width=2)),
            text=f"{label} {value:.0f}%" if big else "",
            textposition="inside" if big else "none",
            insidetextanchor="middle",
            textfont=dict(color=tcolor, size=12),
            hovertemplate=f"<b>{label}</b>: {value:.1f}%<extra></extra>",
        )
    fig.update_layout(
        **_BASE, barmode="stack", height=140, margin=dict(t=10, b=10, l=4, r=4),
        xaxis=dict(range=[0, 100], showticklabels=False, showgrid=False, zeroline=False),
        yaxis=dict(showticklabels=False, showgrid=False),
    )
    return fig


def rating_fig(items: list[dict]):
    ratings = [float(i["rating"]) for i in items if i.get("rating") is not None]
    fig = go.Figure()
    if ratings:
        fig.add_trace(go.Histogram(
            x=ratings, xbins=dict(start=0.5, end=5.5, size=1),
            marker=dict(color=SLATE),
            hovertemplate="%{x:.0f} stars: %{y} reviews<extra></extra>",
        ))
        avg = sum(ratings) / len(ratings)
        ymax = max(fig.data[0].y) * 1.18 if fig.data and fig.data[0].y is not None else None
        fig.add_vline(x=avg, line=dict(color=OCHRE, width=2, dash="dash"),
                      annotation_text=f"average {avg:.1f}", annotation_font_color=OCHRE,
                      annotation_font_size=11, annotation_position="top")
        if ymax:
            fig.update_yaxes(range=[0, ymax])
    fig.update_layout(
        **_BASE, height=300, margin=dict(t=36, b=28, l=12, r=14),
        xaxis=dict(title="Stars", tickvals=[1, 2, 3, 4, 5], gridcolor="rgba(0,0,0,0)", tickfont=dict(color=AXIS)),
        yaxis=dict(title="Reviews", gridcolor=GRID, tickfont=dict(color=AXIS)),
    )
    return fig


def issues_fig(issues):
    """Negative-review counts per issue, sorted by count (monotonic).
    Brick only for Critical (colour with purpose); slate otherwise."""
    if not issues:
        return go.Figure()
    top = sorted(list(issues[:8]), key=lambda i: i.negative_count)  # ascending for h-bar display
    max_neg = max(i.negative_count for i in top) or 1
    fig = go.Figure(go.Bar(
        x=[i.negative_count for i in top],
        y=[i.name for i in top],
        orientation="h",
        marker=dict(color=[BRICK if i.priority == "Critical" else SLATE for i in top]),
        text=[i.negative_count for i in top], textposition="outside",
        textfont=dict(color=INK, size=12),
        hovertemplate="<b>%{y}</b><br>Negative reviews: %{x}<extra></extra>",
    ))
    fig.update_layout(
        **_BASE, height=104 + 36 * len(top), margin=_MARGIN, bargap=0.35,
        xaxis=dict(title="Negative reviews", range=[0, max_neg * 1.16], gridcolor=GRID, tickfont=dict(color=AXIS)),
        yaxis=dict(showgrid=False, tickfont=dict(color=INK)),
    )
    return fig
