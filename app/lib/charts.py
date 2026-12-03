"""Small Plotly chart builders used across tabs."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def squad_bar_chart(df: pd.DataFrame, value_col: str, name_col: str, title: str, y_title: str) -> go.Figure:
    sorted_df = df.sort_values(value_col, ascending=False)
    fig = px.bar(sorted_df, x=name_col, y=value_col, title=title)
    fig.update_layout(xaxis_title="", yaxis_title=y_title, xaxis_tickangle=-45, height=420)
    return fig


def percentile_profile_chart(labels: list[str], values: list[float], title: str) -> go.Figure:
    fig = go.Figure(go.Bar(x=labels, y=values, marker_color="#2E7D32"))
    fig.update_layout(
        title=title,
        yaxis_title="Percentile vs. same-position peers (0-100)",
        yaxis_range=[0, 100],
        height=380,
    )
    fig.add_hline(y=50, line_dash="dot", line_color="gray", annotation_text="league average")
    return fig
