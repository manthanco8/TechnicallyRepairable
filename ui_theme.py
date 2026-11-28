"""Optional shared dark-theme helpers for the Streamlit dashboard."""
from __future__ import annotations
import html
from pathlib import Path

PALETTE = {
    "bg": "#0B0F17", "surface": "#121826", "card": "#161E2E",
    "border": "#263148", "text": "#E6EAF2", "muted": "#94A3B8",
    "teal": "#2DD4BF", "amber": "#F59E0B", "coral": "#F87171", "violet": "#A78BFA",
}
CHART_COLORS = [PALETTE["teal"], PALETTE["amber"], PALETTE["coral"],
                PALETTE["violet"], "#60A5FA", "#34D399", "#F472B6"]
SECTION_DOT = {
    "common_problems": PALETTE["teal"], "repair_outcomes": PALETTE["amber"],
    "repair_barriers": PALETTE["coral"], "repairability": PALETTE["violet"],
}
CSS_PATH = Path(__file__).resolve().parent / "styles.css"


def load_css(path=CSS_PATH):
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError:
        return ""


def inject_css(st=None):
    if st is None:
        import streamlit as st
    css = load_css()
    if css:
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def hero(title, subtitle="", st=None):
    if st is None:
        import streamlit as st
    sub = f"<p>{html.escape(str(subtitle))}</p>" if subtitle else ""
    st.markdown(
        f'<div class="rc-hero"><h1>{html.escape(str(title))}</h1>{sub}</div>',
        unsafe_allow_html=True,
    )


def kpi_row(items, st=None):
    if st is None:
        import streamlit as st
    cards = []
    for label, value, sublabel in items:
        sub = f'<div class="s">{html.escape(str(sublabel))}</div>' if sublabel else ""
        cards.append(
            f'<div class="rc-kpi"><div class="l">{html.escape(str(label))}</div>'
            f'<div class="v">{html.escape(str(value))}</div>{sub}</div>'
        )
    st.markdown('<div class="rc-kpis">' + "".join(cards) + '</div>', unsafe_allow_html=True)


def render_insights(result, show_limitations=True, st=None):
    if st is None:
        import streamlit as st
    esc = html.escape
    parts = [f'<div class="rc-headline">{esc(result.get("headline", ""))}</div>',
             '<div class="rc-insights">']
    titles = result.get("section_titles", {})
    for key, items in result.get("sections", {}).items():
        if not items or (key == "limitations" and not show_limitations):
            continue
        cls = "rc-card limits" if key == "limitations" else "rc-card"
        color = SECTION_DOT.get(key, PALETTE["muted"])
        lis = "".join(f"<li>{esc(str(item))}</li>" for item in items)
        parts.append(
            f'<div class="{cls}"><h4><span class="dot" style="background:{color}"></span>'
            f'{esc(str(titles.get(key, key)))}</h4><ul>{lis}</ul></div>'
        )
    parts.append("</div>")
    for warning in result.get("warnings", []):
        parts.append(f'<div class="rc-note">Note: {esc(str(warning))}</div>')
    st.markdown("".join(parts), unsafe_allow_html=True)


def style_fig(fig, title=None, height=380):
    fig.update_layout(
        template="plotly_dark", height=height,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Segoe UI, Arial, sans-serif", color=PALETTE["text"], size=13),
        colorway=CHART_COLORS, margin=dict(l=10, r=10, t=50 if title else 20, b=10),
        title=dict(text=title, x=0, font=dict(size=17)) if title else None,
        legend=dict(bgcolor="rgba(0,0,0,0)"),
    )
    fig.update_xaxes(gridcolor="#1c2538", zeroline=False, linecolor=PALETTE["border"])
    fig.update_yaxes(gridcolor="#1c2538", zeroline=False, linecolor=PALETTE["border"])
    return fig
