"""Plotly chart builders: squad bars, FIFA-style percentile radars, and
scouting visuals (fit-vs-salary scatter, action-breakdown bars)."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

ACCENT = "#3DA9FC"
ACCENT_WARM = "#F2A93B"
POSITIVE = "#3DDC97"
GRID = "#223049"
PAPER_BG = "rgba(0,0,0,0)"
PLOT_BG = "rgba(0,0,0,0)"
FONT = dict(family="Inter, sans-serif", color="#E7ECF3")


def _dark_layout(fig: go.Figure, **kwargs) -> go.Figure:
    fig.update_layout(
        paper_bgcolor=PAPER_BG,
        plot_bgcolor=PLOT_BG,
        font=FONT,
        margin=dict(t=48, l=30, r=30, b=30),
        **kwargs,
    )
    return fig


def squad_bar_chart(df: pd.DataFrame, value_col: str, name_col: str, title: str, y_title: str) -> go.Figure:
    sorted_df = df.sort_values(value_col, ascending=False)
    fig = px.bar(
        sorted_df, x=name_col, y=value_col, title=title,
        color=value_col, color_continuous_scale=["#1C2940", ACCENT],
    )
    fig.update_traces(marker_line_width=0)
    fig.update_layout(
        xaxis_title="", yaxis_title=y_title, xaxis_tickangle=-45, height=420,
        coloraxis_showscale=False, title_font_size=16,
        xaxis=dict(gridcolor=GRID), yaxis=dict(gridcolor=GRID),
    )
    return _dark_layout(fig)


def percentile_profile_chart(labels: list[str], values: list[float], title: str) -> go.Figure:
    fig = go.Figure(go.Bar(x=labels, y=values, marker_color=ACCENT))
    fig.update_layout(
        title=title,
        yaxis_title="Percentile vs. same-position peers (0-100)",
        yaxis_range=[0, 100],
        height=380,
        xaxis=dict(gridcolor=GRID), yaxis=dict(gridcolor=GRID),
    )
    fig.add_hline(y=50, line_dash="dot", line_color="#8CA0C2", annotation_text="league average")
    return _dark_layout(fig)


def _radar_trace(labels: list[str], values: list[float], name: str, color: str, fill_opacity: float = 0.35) -> go.Scatterpolar:
    closed_labels = labels + [labels[0]]
    closed_values = [v if pd.notna(v) else 0 for v in values] + [values[0] if pd.notna(values[0]) else 0]
    return go.Scatterpolar(
        r=closed_values,
        theta=closed_labels,
        name=name,
        fill="toself",
        fillcolor=color.replace(")", f", {fill_opacity})").replace("rgb", "rgba") if color.startswith("rgb") else color,
        opacity=0.85,
        line=dict(color=color, width=2),
        marker=dict(size=5, color=color),
    )


def pentagon_chart(labels: list[str], values: list[float], title: str, color: str = ACCENT) -> go.Figure:
    """Single-series FIFA/FM-style percentile pentagon (or hexagon for 6 stats)."""
    fig = go.Figure()
    fig.add_trace(_radar_trace(labels, values, title, color))
    fig.update_layout(
        title=title,
        polar=dict(
            bgcolor="rgba(19,27,46,0.4)",
            radialaxis=dict(visible=True, range=[0, 100], gridcolor=GRID, tickfont=dict(size=9, color="#8CA0C2")),
            angularaxis=dict(gridcolor=GRID, tickfont=dict(size=12, color="#E7ECF3")),
        ),
        showlegend=False,
        height=420,
    )
    return _dark_layout(fig)


def pentagon_compare_chart(
    labels: list[str],
    series: list[tuple[str, list[float]]],
    title: str,
) -> go.Figure:
    """Overlay multiple named percentile series on one radar (player-vs-player, or player-vs-tactic-ideal)."""
    colors = [ACCENT, ACCENT_WARM, POSITIVE]
    fig = go.Figure()
    for i, (name, values) in enumerate(series):
        fig.add_trace(_radar_trace(labels, values, name, colors[i % len(colors)]))
    fig.update_layout(
        title=title,
        polar=dict(
            bgcolor="rgba(19,27,46,0.4)",
            radialaxis=dict(visible=True, range=[0, 100], gridcolor=GRID, tickfont=dict(size=9, color="#8CA0C2")),
            angularaxis=dict(gridcolor=GRID, tickfont=dict(size=12, color="#E7ECF3")),
        ),
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=-0.12, xanchor="center", x=0.5),
        height=460,
    )
    return _dark_layout(fig)


def action_breakdown_chart(labels: list[str], raw_values: list[float], title: str) -> go.Figure:
    """Grouped bar of raw per-96 goals-added by action type, signed (+/- vs. zero)."""
    colors = [POSITIVE if v is not None and v >= 0 else "#F25C54" for v in raw_values]
    fig = go.Figure(go.Bar(x=labels, y=raw_values, marker_color=colors))
    fig.add_hline(y=0, line_color="#8CA0C2", line_width=1)
    fig.update_layout(
        title=title, yaxis_title="Goals added / 96 min", height=360,
        xaxis=dict(gridcolor=GRID), yaxis=dict(gridcolor=GRID),
    )
    return _dark_layout(fig)


def fit_vs_salary_scatter(df: pd.DataFrame, title: str = "Fit score vs. base salary") -> go.Figure:
    fig = px.scatter(
        df, x="Base Salary ($)", y="Fit Score", text="Player",
        color="Fit Score", color_continuous_scale=["#1C2940", ACCENT_WARM, POSITIVE],
        size=[14] * len(df) if len(df) else None,
    )
    fig.update_traces(textposition="top center", textfont=dict(size=10, color="#8CA0C2"), marker=dict(line_width=0))
    fig.update_layout(
        title=title, height=420, coloraxis_showscale=False,
        xaxis=dict(gridcolor=GRID, title="Base Salary ($)"),
        yaxis=dict(gridcolor=GRID, title="Fit Score", range=[0, 100]),
    )
    return _dark_layout(fig)
