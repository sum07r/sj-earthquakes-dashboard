"""Injected CSS for the dashboard's visual theme: condensed display font for
headers, card components for KPIs, and table/tab polish."""
import streamlit as st

ACCENT = "#3DA9FC"
ACCENT_WARM = "#F2A93B"
POSITIVE = "#3DDC97"
NEGATIVE = "#F25C54"
CARD_BG = "#131B2E"
CARD_BORDER = "#223049"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Oswald:wght@500;600;700&family=Inter:wght@400;500;600&display=swap');

html, body, [class*="css"] {{
    font-family: 'Inter', sans-serif;
}}
h1, h2, h3, .kpi-value {{
    font-family: 'Oswald', sans-serif !important;
    letter-spacing: 0.02em;
}}
h1 {{ text-transform: uppercase; font-weight: 700 !important; }}

div[data-testid="stAppViewContainer"] {{
    background: radial-gradient(circle at 15% 0%, #16213A 0%, {st.get_option("theme.backgroundColor") or "#0B1120"} 45%);
}}

.kpi-row {{ display: flex; gap: 14px; margin: 4px 0 20px 0; flex-wrap: wrap; }}
.kpi-card {{
    background: linear-gradient(160deg, {CARD_BG} 0%, #0E1526 100%);
    border: 1px solid {CARD_BORDER};
    border-radius: 10px;
    padding: 14px 20px;
    flex: 1;
    min-width: 140px;
    border-left: 3px solid {ACCENT};
}}
.kpi-label {{
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #8CA0C2;
    margin-bottom: 2px;
}}
.kpi-value {{
    font-size: 30px;
    font-weight: 600;
    color: #F4F7FB;
    line-height: 1.1;
}}
.kpi-sub {{ font-size: 12px; color: #6C7E9C; margin-top: 2px; }}

.section-tag {{
    display: inline-block;
    background: rgba(61, 169, 252, 0.12);
    color: {ACCENT};
    border: 1px solid rgba(61, 169, 252, 0.35);
    border-radius: 100px;
    padding: 2px 12px;
    font-size: 12px;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    font-weight: 600;
    margin-bottom: 6px;
}}

div[data-baseweb="tab-list"] {{ gap: 4px; border-bottom: 1px solid {CARD_BORDER}; }}
button[data-baseweb="tab"] {{
    font-family: 'Oswald', sans-serif;
    text-transform: uppercase;
    font-size: 14px;
    letter-spacing: 0.04em;
}}

div[data-testid="stDataFrame"] {{
    border: 1px solid {CARD_BORDER};
    border-radius: 10px;
    overflow: hidden;
}}

div[data-testid="stMetric"] {{
    background: {CARD_BG};
    border: 1px solid {CARD_BORDER};
    border-left: 3px solid {ACCENT};
    border-radius: 10px;
    padding: 10px 16px;
}}

.player-card {{
    background: linear-gradient(160deg, {CARD_BG} 0%, #0E1526 100%);
    border: 1px solid {CARD_BORDER};
    border-radius: 12px;
    padding: 18px 22px;
}}
.player-card .name {{
    font-family: 'Oswald', sans-serif;
    font-size: 24px;
    font-weight: 600;
    color: #F4F7FB;
}}
.player-card .meta {{ color: #8CA0C2; font-size: 13px; }}
</style>
"""


def inject() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def kpi_row(items: list[tuple[str, str, str]]) -> None:
    """items: list of (label, value, sub) tuples."""
    cols = st.columns(len(items))
    for col, (label, value, sub) in zip(cols, items):
        with col:
            st.markdown(
                f"""<div class="kpi-card">
                    <div class="kpi-label">{label}</div>
                    <div class="kpi-value">{value}</div>
                    <div class="kpi-sub">{sub}</div>
                </div>""",
                unsafe_allow_html=True,
            )


def section_tag(text: str) -> None:
    st.markdown(f'<span class="section-tag">{text}</span>', unsafe_allow_html=True)
