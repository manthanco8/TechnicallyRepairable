"""Repairability Intelligence: Streamlit dashboard."""
from __future__ import annotations

import html
import importlib
import inspect
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils.fallback_insights import generate_fallback_insights
from utils.mock_data import generate_mock_data
from utils.normalize import normalize

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
NO_BARRIER = "No barrier recorded"
TEAL, AMBER, CORAL, SLATE = "#2EC4B6", "#F4B942", "#EF6F6C", "#8FA3B8"
OUTCOME_COLORS = {"Repaired": TEAL, "Repairable": AMBER, "Partial": AMBER, "Failed": CORAL, "Unknown": SLATE}

st.set_page_config(page_title="Repairability Intelligence", page_icon="🔧", layout="wide")
try:
    from ui_theme import inject_css
    inject_css(st=st)
except Exception:
    pass

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&display=swap');
html, body, [class*="st-"], .stApp { font-family: 'IBM Plex Sans', 'Segoe UI', sans-serif; }
.block-container { padding-top: 2rem; padding-bottom: 3rem; max-width: 1400px; }
.ri-title { font-size: 2.1rem; font-weight: 700; margin: 0; line-height: 1.15; }
.ri-sub { color: #9AA7B5; margin: .25rem 0 1rem; font-size: 1.02rem; }
.ri-badge { display:inline-block; padding:.22rem .7rem; border-radius:999px; font-size:.8rem; font-weight:600; border:1px solid; margin-left:.75rem; }
.ri-badge.real { color:#2EC4B6; border-color:#2EC4B6; background:rgba(46,196,182,.10); }
.ri-badge.upload { color:#7FB4FF; border-color:#7FB4FF; background:rgba(127,180,255,.10); }
.ri-badge.mock { color:#F4B942; border-color:#F4B942; background:rgba(244,185,66,.10); }
.ri-kpi { background:#171C23; border:1px solid #262E38; border-radius:10px; padding:1rem 1.15rem; height:100%; }
.ri-kpi .lbl { color:#9AA7B5; font-size:.85rem; margin-bottom:.35rem; }
.ri-kpi .val { font-size:1.55rem; font-weight:700; line-height:1.25; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.ri-kpi .sub { color:#9AA7B5; font-size:.8rem; margin-top:.2rem; min-height:1.1rem; }
</style>
""", unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def load_mock() -> pd.DataFrame:
    return generate_mock_data()


def data_stamp() -> tuple:
    files = [ROOT / "data_processor.py", *(sorted(DATA_DIR.glob("*.csv")) if DATA_DIR.exists() else [])]
    return tuple((f.name, f.stat().st_mtime_ns) for f in files if f.exists())


@st.cache_data(show_spinner=False)
def load_project(stamp: tuple) -> tuple[pd.DataFrame | None, str]:
    """Load the official EEE dataset through Member 2's processor."""
    module_path = ROOT / "data_processor.py"
    if module_path.exists():
        try:
            mod = importlib.import_module("data_processor")
            mod = importlib.reload(mod)
            loader = getattr(mod, "load_data", None)
            if callable(loader):
                required = [p for p in inspect.signature(loader).parameters.values()
                            if p.default is p.empty and p.kind in
                            (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)]
                if not required:
                    result = loader()
                    if isinstance(result, pd.DataFrame) and not result.empty:
                        return normalize(result), "data_processor.load_data()"
        except Exception as exc:
            return None, f"Project dataset unavailable ({type(exc).__name__}: {exc})"
    return None, "No ORDS EEE dataset found. See data/README.md."


def read_csv(src) -> pd.DataFrame:
    try:
        return pd.read_csv(src, encoding="utf-8")
    except UnicodeDecodeError:
        if hasattr(src, "seek"):
            src.seek(0)
        return pd.read_csv(src, encoding="latin-1")


with st.sidebar:
    st.markdown("### Data source")
    source = st.radio("Source", ["Project dataset", "Upload CSV", "Mock data"],
                      label_visibility="collapsed")

df_all: pd.DataFrame | None = None
mode, mode_note = "mock", ""
if source == "Project dataset":
    df_all, mode_note = load_project(data_stamp())
    if df_all is not None:
        mode = "real"
elif source == "Upload CSV":
    with st.sidebar:
        upload = st.file_uploader("Repair CSV", type=["csv"])
    if upload is not None:
        try:
            df_all = normalize(read_csv(upload))
            mode, mode_note = "upload", upload.name
        except Exception as exc:
            st.sidebar.error(f"Could not read that file: {exc}")
    else:
        st.sidebar.info("Upload a CSV with columns like category, problem, status, barrier and date.")
elif source == "Mock data":
    mode_note = "Synthetic demonstration records"

if df_all is None:
    df_all = normalize(load_mock())
    mode = "mock"

badges = {"real": ("Real data", "real"), "upload": ("Uploaded CSV", "upload"),
          "mock": ("Mock data", "mock")}
label, badge_class = badges[mode]
st.markdown(
    f'<p class="ri-title">Repairability Intelligence<span class="ri-badge {badge_class}">{label}</span></p>'
    '<p class="ri-sub">What breaks, whether it gets fixed, and what stands in the way.</p>',
    unsafe_allow_html=True,
)
if mode == "mock":
    st.warning("Demo Mode: showing synthetic repair records, not real ORA statistics.")
    if mode_note:
        st.caption(mode_note)
elif mode_note:
    st.caption(f"Source: {mode_note}")


def has(column: str) -> bool:
    return column in df_all.columns


def options_for(column: str) -> list[str]:
    if not has(column):
        return []
    values = df_all[column].fillna(NO_BARRIER) if column == "barrier" else df_all[column]
    return sorted(values.dropna().astype(str).unique().tolist())


FILTERS = [("category", "Device category"), ("status", "Repair outcome"),
           ("barrier", "Repair barrier")]
signature = f"{mode}_{len(df_all)}_{len(df_all.columns)}"
options = {column: options_for(column) for column, _ in FILTERS}
year_bounds = None
if has("year") and df_all["year"].nunique() >= 2:
    year_bounds = (int(df_all["year"].min()), int(df_all["year"].max()))


def reset_filters():
    for column, _ in FILTERS:
        st.session_state[f"filter_{column}_{signature}"] = options[column]
    if year_bounds:
        st.session_state[f"filter_year_{signature}"] = year_bounds


mask = pd.Series(True, index=df_all.index)
with st.sidebar:
    st.markdown("### Filters")
    for column, title in FILTERS:
        if not options[column]:
            continue
        key = f"filter_{column}_{signature}"
        st.session_state[key] = [v for v in st.session_state.get(key, options[column])
                                 if v in options[column]]
        chosen = st.multiselect(title, options[column], key=key)
        series = df_all[column].fillna(NO_BARRIER) if column == "barrier" else df_all[column]
        mask &= series.astype(str).isin(chosen)
    if year_bounds:
        key = f"filter_year_{signature}"
        st.session_state.setdefault(key, year_bounds)
        year_range = st.slider("Year range", year_bounds[0], year_bounds[1],
                                value=year_bounds, key=key)
        mask &= df_all["year"].isna() | df_all["year"].between(year_range[0], year_range[1])
    st.button("Reset filters", on_click=reset_filters)

df = df_all.loc[mask].copy()
st.sidebar.caption(f"Showing **{len(df):,}** of **{len(df_all):,}** records")
if df.empty:
    st.info("No records match the current filters. Widen the selection or reset the filters.")
    st.stop()

known = df[df["status"].isin(["Repaired", "Failed"])] if has("status") else df.iloc[0:0]
success = f"{(known['status'] == 'Repaired').mean() * 100:.1f}%" if len(known) else "n/a"
problems = df["problem"].dropna() if has("problem") else pd.Series(dtype="object")
barriers = df["barrier"].dropna() if has("barrier") else pd.Series(dtype="object")
top_fault = str(problems.value_counts().index[0]) if len(problems) else "n/a"
top_fault_sub = f"{problems.value_counts().iloc[0]:,} reports" if len(problems) else "No fault data"
top_barrier = str(barriers.value_counts().index[0]) if len(barriers) else "n/a"
top_barrier_sub = f"{barriers.value_counts().iloc[0]:,} reports" if len(barriers) else "No barrier data"

kpis = [
    ("Total recorded repairs", f"{len(df):,}", f"{len(known):,} with a conclusive outcome"),
    ("Repair success rate", success, "Fixed / (Fixed + End of life)"),
    ("Top reported problem", top_fault, top_fault_sub),
    ("Most recorded barrier", top_barrier, top_barrier_sub),
]
for column, (title, value, subtitle) in zip(st.columns(4), kpis):
    column.markdown(
        f'<div class="ri-kpi"><div class="lbl">{html.escape(title)}</div>'
        f'<div class="val" title="{html.escape(value)}">{html.escape(value)}</div>'
        f'<div class="sub">{html.escape(subtitle)}</div></div>',
        unsafe_allow_html=True,
    )
st.write("")


def style(fig: go.Figure, height: int = 380) -> go.Figure:
    fig.update_layout(
        template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        height=height, margin=dict(l=10, r=30, t=10, b=10),
        font=dict(color="#E8ECF1"), legend=dict(orientation="h", y=1.08, x=0),
    )
    fig.update_xaxes(gridcolor="rgba(255,255,255,0.07)", zeroline=False)
    fig.update_yaxes(gridcolor="rgba(255,255,255,0.07)", zeroline=False)
    return fig


def horizontal_bar(series: pd.Series, color: str, xlabel: str) -> go.Figure:
    top = series.head(10).iloc[::-1]
    figure = go.Figure(go.Bar(
        x=top.values, y=top.index.astype(str), orientation="h", marker_color=color,
        text=top.values, textposition="outside", cliponaxis=False,
    ))
    figure.update_xaxes(title=xlabel)
    figure.update_yaxes(automargin=True)
    return style(figure)


left, right = st.columns(2)
with left:
    st.subheader("Common problems")
    if has("problem") and problems.any():
        st.plotly_chart(horizontal_bar(problems.value_counts(), TEAL, "Reports"), width="stretch")
    else:
        st.info("No recorded problem descriptions in this selection.")
with right:
    st.subheader("Repair outcomes")
    if has("status"):
        counts = df["status"].value_counts()
        figure = go.Figure(go.Pie(
            labels=counts.index, values=counts.values, hole=0.58, sort=False,
            marker=dict(colors=[OUTCOME_COLORS.get(v, SLATE) for v in counts.index]),
            textinfo="percent+label", textposition="outside",
        ))
        figure.update_layout(showlegend=False)
        st.plotly_chart(style(figure), width="stretch")
    else:
        st.info("No repair status column found.")

left, right = st.columns(2)
with left:
    st.subheader("Common repair barriers")
    if len(barriers):
        st.plotly_chart(horizontal_bar(barriers.value_counts(), CORAL, "Reports"), width="stretch")
    else:
        st.info("No recorded repair barriers in this selection.")
with right:
    st.subheader("Repair trends over time")
    period = None
    if has("date") and df["date"].notna().any():
        dates = df["date"].dropna()
        span_months = (dates.max().year - dates.min().year) * 12 + dates.max().month - dates.min().month
        period = df["date"].dt.to_period("M" if span_months <= 36 else "Q").dt.to_timestamp()
    elif has("year") and df["year"].notna().any():
        period = pd.to_datetime(df["year"].dropna().astype(int).astype(str), format="%Y")
    if period is not None and period.nunique() >= 2:
        trend = pd.DataFrame(index=df.index)
        trend["period"] = period
        if has("status"):
            trend["status"] = df["status"]
        trend = trend.dropna(subset=["period"])
        volume = trend.groupby("period").size()
        figure = go.Figure(go.Bar(x=volume.index, y=volume.values, name="Repairs",
                                  marker_color="rgba(46,196,182,0.45)"))
        if has("status"):
            conclusive = trend[trend["status"].isin(["Repaired", "Failed"])]
            rates = conclusive.groupby("period")["status"].apply(
                lambda values: (values == "Repaired").mean() * 100
            )
            figure.add_trace(go.Scatter(
                x=rates.index, y=rates.values, name="Success rate (%)", yaxis="y2",
                mode="lines+markers", line=dict(color=AMBER, width=3),
            ))
            figure.update_layout(yaxis2=dict(
                overlaying="y", side="right", range=[0, 100], showgrid=False,
                title="Success %"
            ))
        figure.update_layout(yaxis_title="Repairs")
        st.plotly_chart(style(figure), width="stretch")
    else:
        st.info("Trend chart needs at least two valid time periods.")


st.subheader("Key insights and recommendations")
try:
    from insights import generate_insights
    from ui_theme import render_insights
    outcome_counts = df["status"].value_counts().to_dict() if has("status") else {}
    stats = {"total_records": int(len(df)), "outcomes": outcome_counts}
    fault_counts = problems.value_counts() if len(problems) else None
    barrier_counts = barriers.value_counts() if len(barriers) else None
    selected_categories = df["category"].dropna().astype(str).unique().tolist() if has("category") else []
    selected_category = selected_categories[0] if len(selected_categories) == 1 else None
    insight_result = generate_insights(stats, fault_counts, barrier_counts, selected_category)
    render_insights(insight_result, st=st)
except Exception as exc:
    st.caption(f"Detailed insights unavailable ({type(exc).__name__}); showing basic summaries.")
    for tip in generate_fallback_insights(df):
        st.markdown(f'<div class="ri-kpi">{html.escape(tip)}</div>', unsafe_allow_html=True)

with st.expander("Data explorer", expanded=False):
    st.dataframe(df, width="stretch", hide_index=True)
    st.download_button(
        "Download filtered CSV", df.to_csv(index=False).encode("utf-8"),
        file_name="filtered_repairs.csv", mime="text/csv",
    )
