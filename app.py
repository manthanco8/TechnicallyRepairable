"""Repairability Intelligence — Interactive Electronics Repair Analytics Dashboard."""

from __future__ import annotations

import html
import importlib
import inspect
import re
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils.mock_data import get_mock_data

# ---------------------------------------------------------------------------
# Page Configuration & Paths
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Repairability Intelligence",
    page_icon="🛠️",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

OUTCOME_COLORS: dict[str, str] = {
    "Succeeded": "#10B981",
    "Partial": "#F59E0B",
    "Failed": "#F43F5E",
    "Unknown": "#64748B",
}

_COLUMN_ALIASES: dict[str, tuple[str, ...]] = {
    "device_category": (
        "device_category",
        "category",
        "product_category",
        "device_type",
        "device",
        "product",
        "appliance",
        "item_category",
        "product_group",
    ),
    "brand": (
        "brand",
        "manufacturer",
        "make",
        "oem",
        "company",
        "brand_name",
    ),
    "problem": (
        "problem",
        "fault",
        "issue",
        "defect",
        "symptom",
        "failure_mode",
        "problem_type",
        "fault_type",
        "repair_issue",
    ),
    "repair_status": (
        "repair_status",
        "status",
        "outcome",
        "result",
        "repair_outcome",
        "fixed",
        "repaired",
        "success",
    ),
    "repair_barrier": (
        "repair_barrier",
        "barrier",
        "barriers",
        "obstacle",
        "repair_obstacle",
        "reason_not_fixed",
        "failure_reason",
        "blocking_factor",
    ),
    "repair_date": (
        "repair_date",
        "date",
        "event_date",
        "created_at",
        "logged_date",
        "timestamp",
        "repair_timestamp",
        "month",
    ),
    "year": (
        "year",
        "repair_year",
        "event_year",
        "yr",
    ),
}

_SUCCEEDED_VALUES = {
    "succeeded",
    "success",
    "fixed",
    "repaired",
    "yes",
    "true",
    "1",
    "working",
    "complete",
    "completed",
    "resolved",
    "pass",
    "passed",
}
_PARTIAL_VALUES = {
    "partial",
    "partially fixed",
    "repairable",
    "pending",
    "in progress",
    "wip",
    "temporary",
    "workaround",
    "possible",
}
_FAILED_VALUES = {
    "failed",
    "fail",
    "end of life",
    "eol",
    "unrepairable",
    "no",
    "false",
    "0",
    "not fixed",
    "beyond repair",
    "scrapped",
    "broken",
    "unsuccessful",
}
_BENIGN_BARRIERS = {
    "",
    "none",
    "none reported",
    "no barrier",
    "no barrier reported",
    "no barrier / smooth repair",
    "smooth repair",
    "no obstacle",
    "n/a",
    "na",
    "not applicable",
    "unknown",
    "nan",
}


# ---------------------------------------------------------------------------
# Styling & Layout Helpers
# ---------------------------------------------------------------------------
def _stretch_kwargs(widget_fn: Any) -> dict[str, Any]:
    """Return width='stretch' on newer Streamlit or use_container_width=True on older."""
    params = inspect.signature(widget_fn).parameters
    if "width" in params:
        return {"width": "stretch"}
    return {"use_container_width": True}


def inject_custom_css() -> None:
    """Inject modern dark-slate dashboard CSS."""
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 1.4rem;
            padding-bottom: 2.5rem;
        }
        [data-testid="stSidebar"] {
            border-right: 1px solid rgba(148, 163, 184, 0.14);
        }
        .ri-header {
            display: flex;
            flex-wrap: wrap;
            justify-content: space-between;
            align-items: center;
            gap: 1rem;
            padding: 1.25rem 1.5rem;
            margin-bottom: 1rem;
            border-radius: 16px;
            background: radial-gradient(circle at top right, rgba(168, 85, 247, 0.16), transparent 45%),
                        radial-gradient(circle at bottom left, rgba(34, 211, 238, 0.14), transparent 50%),
                        linear-gradient(135deg, rgba(15, 23, 42, 0.96), rgba(7, 11, 20, 0.92));
            border: 1px solid rgba(34, 211, 238, 0.28);
            box-shadow: 0 12px 32px rgba(2, 6, 23, 0.55);
        }
        .ri-title {
            font-size: 1.9rem;
            font-weight: 800;
            letter-spacing: -0.02em;
            background: linear-gradient(90deg, #F8FAFC 0%, #22D3EE 65%, #C084FC 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin: 0;
            line-height: 1.2;
        }
        .ri-subtitle {
            font-size: 0.95rem;
            color: #94A3B8;
            margin: 0.3rem 0 0 0;
        }
        .ri-badge {
            display: inline-flex;
            align-items: center;
            gap: 0.45rem;
            padding: 0.42rem 0.9rem;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 600;
            letter-spacing: 0.04em;
            text-transform: uppercase;
            white-space: nowrap;
        }
        .ri-badge-demo {
            background: rgba(245, 158, 11, 0.14);
            color: #FBBF24;
            border: 1px solid rgba(245, 158, 11, 0.35);
        }
        .ri-badge-live {
            background: rgba(16, 185, 129, 0.14);
            color: #34D399;
            border: 1px solid rgba(16, 185, 129, 0.35);
        }
        .ri-badge-csv {
            background: rgba(56, 189, 248, 0.14);
            color: #38BDF8;
            border: 1px solid rgba(56, 189, 248, 0.35);
        }
        .demo-banner {
            display: flex;
            align-items: center;
            gap: 0.75rem;
            padding: 0.8rem 1.1rem;
            margin-bottom: 1.15rem;
            border-radius: 12px;
            background: rgba(245, 158, 11, 0.11);
            border: 1px solid rgba(245, 158, 11, 0.36);
            color: #FDE68A;
            font-size: 0.92rem;
            font-weight: 500;
        }
        .demo-banner code {
            background: rgba(15, 23, 42, 0.7);
            color: #FBBF24;
            padding: 0.12rem 0.4rem;
            border-radius: 5px;
            font-size: 0.85rem;
        }
        /* Streamlit search input styling */
        div[data-testid="stTextInput"] {
            margin-bottom: 0.9rem;
        }
        div[data-testid="stTextInput"] [data-baseweb="input"] {
            background: rgba(15, 23, 42, 0.88) !important;
            border: 1px solid rgba(56, 189, 248, 0.28) !important;
            border-radius: 12px !important;
            box-shadow: 0 4px 18px rgba(2, 6, 23, 0.35) !important;
            transition: border-color 0.18s ease, box-shadow 0.18s ease, background 0.18s ease !important;
            padding-left: 0.75rem !important;
        }
        div[data-testid="stTextInput"] [data-baseweb="input"]:focus-within {
            border-color: #38BDF8 !important;
            box-shadow: 0 0 0 3px rgba(56, 189, 248, 0.18), 0 8px 24px rgba(2, 6, 23, 0.45) !important;
            background: rgba(15, 23, 42, 0.98) !important;
        }
        div[data-testid="stTextInput"] [data-baseweb="base-input"] {
            background: transparent !important;
            border: none !important;
        }
        div[data-testid="stTextInput"] input {
            background: transparent !important;
            border: none !important;
            box-shadow: none !important;
            color: #F8FAFC !important;
            font-size: 0.94rem !important;
            padding: 0.72rem 0.85rem 0.72rem 2.15rem !important;
            background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='17' height='17' viewBox='0 0 24 24' fill='none' stroke='%2338BDF8' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='11' cy='11' r='8'/%3E%3Cpath d='m21 21-4.3-4.3'/%3E%3C/svg%3E") !important;
            background-repeat: no-repeat !important;
            background-position: 0.35rem center !important;
        }
        div[data-testid="stTextInput"] input::placeholder {
            color: #64748B !important;
        }
        .kpi-card {
            background: linear-gradient(155deg, rgba(17, 24, 39, 0.95), rgba(15, 23, 42, 0.8));
            border: 1px solid rgba(148, 163, 184, 0.18);
            border-radius: 14px;
            padding: 1.05rem 1.15rem;
            min-height: 118px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            transition: transform 0.16s ease, border-color 0.16s ease, box-shadow 0.16s ease;
        }
        .kpi-card:hover {
            transform: translateY(-2px);
            border-color: rgba(56, 189, 248, 0.48);
            box-shadow: 0 8px 24px rgba(15, 23, 42, 0.45);
        }
        .kpi-label {
            font-size: 0.78rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: #94A3B8;
            margin-bottom: 0.35rem;
        }
        .kpi-value {
            font-size: 1.65rem;
            font-weight: 700;
            color: #F8FAFC;
            line-height: 1.2;
            word-break: break-word;
        }
        .kpi-value-sm {
            font-size: 1.22rem;
            font-weight: 700;
            color: #F8FAFC;
            line-height: 1.25;
            word-break: break-word;
        }
        .kpi-sub {
            font-size: 0.82rem;
            color: #38BDF8;
            margin-top: 0.45rem;
        }
        .section-heading {
            font-size: 1.12rem;
            font-weight: 650;
            color: #F1F5F9;
            margin: 0.35rem 0 0.65rem 0;
            letter-spacing: -0.01em;
        }
        .insight-card {
            background: rgba(17, 24, 39, 0.82);
            border: 1px solid rgba(148, 163, 184, 0.15);
            border-left: 4px solid #38BDF8;
            border-radius: 10px;
            padding: 0.85rem 1.05rem;
            margin-bottom: 0.65rem;
        }
        .insight-card.tone-positive { border-left-color: #10B981; }
        .insight-card.tone-warning  { border-left-color: #F59E0B; }
        .insight-card.tone-alert    { border-left-color: #EF4444; }
        .insight-title {
            font-size: 0.94rem;
            font-weight: 650;
            color: #F8FAFC;
            margin-bottom: 0.22rem;
        }
        .insight-detail {
            font-size: 0.88rem;
            color: #CBD5E1;
            line-height: 1.45;
        }
        .sidebar-counter {
            background: rgba(56, 189, 248, 0.09);
            border: 1px solid rgba(56, 189, 248, 0.26);
            border-radius: 10px;
            padding: 0.7rem 0.9rem;
            margin: 0.65rem 0 0.85rem 0;
            font-size: 0.88rem;
            color: #E2E8F0;
        }
        .sidebar-counter strong {
            color: #38BDF8;
            font-size: 1rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Data Normalization & Safe Loaders
# ---------------------------------------------------------------------------
def _normalize_col_key(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(name).strip().lower()).strip("_")


def _normalize_status_value(val: Any) -> str:
    if pd.isna(val):
        return "Unknown"
    if isinstance(val, bool):
        return "Succeeded" if val else "Failed"

    cleaned = str(val).strip().lower()
    if not cleaned or cleaned in {"nan", "none", "null", "n/a", "na"}:
        return "Unknown"
    if cleaned in _SUCCEEDED_VALUES:
        return "Succeeded"
    if cleaned in _PARTIAL_VALUES:
        return "Partial"
    if cleaned in _FAILED_VALUES:
        return "Failed"

    if any(token in cleaned for token in ("unrepair", "not fix", "end of life", "beyond repair", "fail", "scrap")):
        return "Failed"
    if any(token in cleaned for token in ("partial", "repairable", "pending", "work in progress")):
        return "Partial"
    if any(token in cleaned for token in ("fix", "repair", "succeed", "success", "resolv")):
        return "Succeeded"
    return str(val).strip().title()


def _is_benign_barrier(val: Any) -> bool:
    if pd.isna(val):
        return True
    return str(val).strip().lower() in _BENIGN_BARRIERS


def normalize_repair_dataframe(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, bool]]:
    """Map flexible CSV column variations to canonical schema without crashing."""
    df = raw_df.copy()
    df.columns = [str(col).strip() for col in df.columns]

    normalized_lookup: dict[str, str] = {}
    for original_col in df.columns:
        key = _normalize_col_key(original_col)
        if key not in normalized_lookup:
            normalized_lookup[key] = original_col

    rename_map: dict[str, str] = {}
    found_canonical: set[str] = set()
    for canonical, aliases in _COLUMN_ALIASES.items():
        if canonical in df.columns:
            found_canonical.add(canonical)
            continue
        for alias in aliases:
            if alias in normalized_lookup:
                source_col = normalized_lookup[alias]
                if source_col not in rename_map and canonical not in df.columns:
                    rename_map[source_col] = canonical
                    found_canonical.add(canonical)
                    break

    if rename_map:
        df = df.rename(columns=rename_map)

    capabilities = {
        "category": "device_category" in df.columns,
        "brand": "brand" in df.columns,
        "problem": "problem" in df.columns,
        "status": "repair_status" in df.columns,
        "barrier": "repair_barrier" in df.columns,
        "date": False,
        "year": False,
    }

    if capabilities["category"]:
        df["device_category"] = (
            df["device_category"].fillna("Uncategorized").astype(str).str.strip().replace("", "Uncategorized")
        )
    else:
        df["device_category"] = "Uncategorized"

    if capabilities["brand"]:
        df["brand"] = (
            df["brand"].fillna("Generic / Other").astype(str).str.strip().replace("", "Generic / Other")
        )
    else:
        df["brand"] = "Generic / Other"

    if capabilities["problem"]:
        df["problem"] = df["problem"].fillna("Unspecified Fault").astype(str).str.strip().replace("", "Unspecified Fault")
    else:
        df["problem"] = "Unspecified Fault"

    if capabilities["status"]:
        df["repair_status"] = df["repair_status"].map(_normalize_status_value)
    else:
        df["repair_status"] = "Unknown"

    if capabilities["barrier"]:
        df["repair_barrier"] = (
            df["repair_barrier"].fillna("No Barrier Reported").astype(str).str.strip().replace("", "No Barrier Reported")
        )
    else:
        df["repair_barrier"] = "No Barrier Reported"

    if "repair_date" in df.columns:
        parsed_dates = pd.to_datetime(df["repair_date"], errors="coerce")
        if getattr(parsed_dates.dt, "tz", None) is not None:
            parsed_dates = parsed_dates.dt.tz_localize(None)
        if parsed_dates.notna().any():
            df["repair_date"] = parsed_dates
            capabilities["date"] = True

    if "year" in df.columns:
        parsed_years = pd.to_numeric(df["year"], errors="coerce")
        if parsed_years.notna().any():
            df["year"] = parsed_years.round().astype("Int64")
            capabilities["year"] = True
    elif capabilities["date"]:
        df["year"] = df["repair_date"].dt.year.astype("Int64")
        capabilities["year"] = True

    return df, capabilities


def _invoke_member2_fn(fn: Any) -> Any:
    """Call a Member 2 loader/processor function safely matching its signature."""
    sig = inspect.signature(fn)
    required_params = [
        p
        for p in sig.parameters.values()
        if p.default is inspect.Parameter.empty
        and p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
    ]
    if not required_params:
        return fn()

    first_name = required_params[0].name.lower()
    csv_files = sorted(DATA_DIR.glob("*.csv")) if DATA_DIR.exists() else []
    if any(tok in first_name for tok in ("dir", "folder")):
        return fn(DATA_DIR)
    if csv_files and any(tok in first_name for tok in ("path", "file", "csv", "source")):
        return fn(csv_files[0])
    raise TypeError(f"Unsupported required parameter '{required_params[0].name}' in data_processor.{fn.__name__}")


def load_project_dataset() -> tuple[pd.DataFrame | None, str, str | None]:
    """Attempt to load data via Member 2's data_processor.py or data/*.csv."""
    try:
        importlib.invalidate_caches()
        dp_module = importlib.import_module("data_processor")
    except ImportError:
        dp_module = None
    except Exception as exc:
        return None, "demo", f"Could not import data_processor.py ({exc})."

    if dp_module is not None:
        try:
            df: pd.DataFrame | None = None
            loader_used = ""
            for fn_name in ("load_and_process_data", "load_data", "get_clean_data", "get_data"):
                fn = getattr(dp_module, fn_name, None)
                if callable(fn):
                    result = _invoke_member2_fn(fn)
                    if isinstance(result, pd.DataFrame):
                        df = result
                        loader_used = f"data_processor.{fn_name}()"
                        break

            process_fn = getattr(dp_module, "process_data", None)
            if callable(process_fn):
                if df is None:
                    result = _invoke_member2_fn(process_fn)
                    if isinstance(result, pd.DataFrame):
                        df = result
                        loader_used = "data_processor.process_data()"
                else:
                    params = list(inspect.signature(process_fn).parameters.values())
                    if params:
                        processed = process_fn(df)
                        if isinstance(processed, pd.DataFrame):
                            df = processed
                            loader_used = f"{loader_used} -> process_data()"

            if df is not None and not df.empty:
                return df, f"Project Dataset ({loader_used})", None
        except Exception as exc:
            return None, "demo", f"data_processor.py fallback triggered ({exc})."

    if DATA_DIR.exists():
        csv_files = sorted(DATA_DIR.glob("*.csv"))
        if csv_files:
            try:
                df = pd.read_csv(csv_files[0], encoding="utf-8")
                if not df.empty:
                    return df, f"Project Dataset ({csv_files[0].name})", None
            except Exception as exc:
                return None, "demo", f"Failed to read {csv_files[0].name} ({exc})."

    return None, "demo", None


@st.cache_data(show_spinner=False)
def read_uploaded_csv(file_bytes: bytes) -> pd.DataFrame:
    """Read uploaded CSV bytes with UTF-8 first and safe encoding fallbacks."""
    from io import BytesIO

    for enc in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            return pd.read_csv(BytesIO(file_bytes), encoding=enc)
        except UnicodeDecodeError:
            continue
    return pd.read_csv(BytesIO(file_bytes), encoding="utf-8", errors="replace")


# ---------------------------------------------------------------------------
# Member 3 Integration & Fallback Insights
# ---------------------------------------------------------------------------
def generate_fallback_insights(df: pd.DataFrame, capabilities: dict[str, bool]) -> list[dict[str, str]]:
    """Generate 3-5 data-driven plain-English takeaways from the filtered DataFrame.

    Structured so swapping in Member 3's `insights.py` requires only one import.
    """
    if df.empty:
        return [
            {
                "title": "No Matching Records",
                "detail": "Adjust or reset your sidebar filters to generate insights for this dataset slice.",
                "tone": "warning",
            }
        ]

    insights: list[dict[str, str]] = []
    total = len(df)

    # 1. Overall repairability outcome takeaway
    if capabilities["status"]:
        succeeded = int((df["repair_status"] == "Succeeded").sum())
        partial = int((df["repair_status"] == "Partial").sum())
        failed = int((df["repair_status"] == "Failed").sum())
        rate = (succeeded / total) * 100
        tone = "positive" if rate >= 65 else ("warning" if rate >= 45 else "alert")
        insights.append(
            {
                "title": f"Overall Repair Success Rate: {rate:.1f}%",
                "detail": (
                    f"Out of {total:,} filtered attempts, {succeeded:,} succeeded, {partial:,} were partial/repairable, "
                    f"and {failed:,} ended unrepairable ({(failed / total) * 100:.1f}% failure rate)."
                ),
                "tone": tone,
            }
        )

    # 2. Dominant failure mode & primary category driver
    if capabilities["problem"]:
        top_problem = str(df["problem"].value_counts().idxmax())
        top_prob_count = int(df["problem"].value_counts().iloc[0])
        top_prob_pct = (top_prob_count / total) * 100
        driver_note = ""
        if capabilities["category"]:
            top_cat_for_prob = str(df.loc[df["problem"] == top_problem, "device_category"].value_counts().idxmax())
            driver_note = f", driven most heavily by {top_cat_for_prob} devices"
        insights.append(
            {
                "title": f"Leading Failure Mode: {top_problem}",
                "detail": (
                    f"{top_problem} accounts for {top_prob_count:,} repairs ({top_prob_pct:.1f}% of total volume)"
                    f"{driver_note}."
                ),
                "tone": "info",
            }
        )

    # 3. Systemic barrier impact
    if capabilities["barrier"]:
        real_barriers = df.loc[~df["repair_barrier"].map(_is_benign_barrier), "repair_barrier"]
        if not real_barriers.empty:
            top_barrier = str(real_barriers.value_counts().idxmax())
            top_b_count = int(real_barriers.value_counts().iloc[0])
            b_share = (top_b_count / len(real_barriers)) * 100
            insights.append(
                {
                    "title": f"Top Systemic Obstacle: {top_barrier}",
                    "detail": (
                        f"Among {len(real_barriers):,} repairs encountering documented friction, '{top_barrier}' "
                        f"represents {b_share:.1f}% ({top_b_count:,} cases) — making it the highest-leverage fix for right-to-repair efforts."
                    ),
                    "tone": "alert",
                }
            )

    # 4. Category repairability gap
    if capabilities["category"] and capabilities["status"] and df["device_category"].nunique() > 1:
        cat_stats = (
            df.assign(_ok=(df["repair_status"] == "Succeeded").astype(int))
            .groupby("device_category", as_index=False)
            .agg(count=("_ok", "size"), success_rate=("_ok", "mean"))
        )
        eligible = cat_stats[cat_stats["count"] >= max(3, int(total * 0.03))]
        if len(eligible) >= 2:
            best_row = eligible.sort_values(["success_rate", "count"], ascending=[False, False]).iloc[0]
            worst_row = eligible.sort_values(["success_rate", "count"], ascending=[True, False]).iloc[0]
            gap_pts = (float(best_row["success_rate"]) - float(worst_row["success_rate"])) * 100
            insights.append(
                {
                    "title": f"Category Repairability Gap: {gap_pts:.1f} Percentage Points",
                    "detail": (
                        f"{best_row['device_category']} achieves the highest success rate at "
                        f"{float(best_row['success_rate']) * 100:.1f}% (n={int(best_row['count'])}), whereas "
                        f"{worst_row['device_category']} lags at {float(worst_row['success_rate']) * 100:.1f}% "
                        f"(n={int(worst_row['count'])})."
                    ),
                    "tone": "warning",
                }
            )

    # 5. Actionable recommendation
    if capabilities["barrier"]:
        real_barriers = df.loc[~df["repair_barrier"].map(_is_benign_barrier), "repair_barrier"]
        if not real_barriers.empty:
            top_b = str(real_barriers.value_counts().idxmax()).lower()
            if "part" in top_b or "discontinued" in top_b:
                rec = "Prioritize spare-part inventory pooling and modular third-party component sourcing for high-failure assemblies."
            elif "glue" in top_b or "screw" in top_b or "tool" in top_b:
                rec = "Standardize fastener kits, thermal adhesive softening guides, and pre-repair teardown checklists to cut disassembly failures."
            elif "manual" in top_b or "schematic" in top_b:
                rec = "Publish open diagnostic schematics and board-level troubleshooting guides for the highest-volume device categories."
            elif "cost" in top_b:
                rec = "Bundle common wear-item replacements (batteries, ports) to bring component + labor cost well below replacement value."
            else:
                rec = "Target design-for-repair advocacy and technician training toward the most frequent category-specific bottlenecks."
            insights.append(
                {
                    "title": "Recommended Intervention",
                    "detail": rec,
                    "tone": "positive",
                }
            )

    return insights[:5]


def _normalize_member3_output(raw_output: Any) -> list[dict[str, str]]:
    """Coerce flexible insights.py return formats into uniform insight dicts."""
    normalized: list[dict[str, str]] = []
    if raw_output is None:
        return normalized

    if isinstance(raw_output, str):
        lines = [line.strip(" -•*\t") for line in raw_output.splitlines() if line.strip()]
        for idx, line in enumerate(lines[:6], start=1):
            normalized.append({"title": f"Insight {idx}", "detail": line, "tone": "info"})
        return normalized

    if isinstance(raw_output, dict):
        items: list[Any] = []
        for key in ("insights", "takeaways", "recommendations", "items"):
            val = raw_output.get(key)
            if isinstance(val, list):
                items.extend(val)
        if not items:
            for k, v in raw_output.items():
                normalized.append({"title": str(k).replace("_", " ").title(), "detail": str(v), "tone": "info"})
            return normalized[:6]
        raw_output = items

    if isinstance(raw_output, list):
        for idx, item in enumerate(raw_output[:6], start=1):
            if isinstance(item, dict):
                title = str(item.get("title") or item.get("heading") or f"Insight {idx}")
                detail = str(item.get("detail") or item.get("description") or item.get("text") or item.get("message") or "")
                tone = str(item.get("tone") or item.get("severity") or "info").lower()
                if detail:
                    normalized.append({"title": title, "detail": detail, "tone": tone})
            elif isinstance(item, str) and item.strip():
                normalized.append({"title": f"Insight {idx}", "detail": item.strip(), "tone": "info"})
    return normalized


def get_insights_payload(df: pd.DataFrame, capabilities: dict[str, bool]) -> tuple[list[dict[str, str]], str]:
    """Use Member 3's insights.py if available; otherwise use built-in fallback."""
    try:
        importlib.invalidate_caches()
        insights_mod = importlib.import_module("insights")
    except ImportError:
        insights_mod = None
    except Exception:
        insights_mod = None

    if insights_mod is not None:
        for fn_name in ("generate_insights", "get_insights", "analyze_repairs", "build_insights"):
            fn = getattr(insights_mod, fn_name, None)
            if callable(fn):
                try:
                    raw = fn(df)
                    parsed = _normalize_member3_output(raw)
                    if parsed:
                        return parsed, f"insights.{fn_name}()"
                except Exception:
                    break

    return generate_fallback_insights(df, capabilities), "Built-in Fallback Engine"


# ---------------------------------------------------------------------------
# Plotly Chart Builders
# ---------------------------------------------------------------------------
def _apply_dark_layout(fig: go.Figure, height: int = 370) -> go.Figure:
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=height,
        margin=dict(l=10, r=24, t=18, b=16),
        font=dict(family="Inter, system-ui, -apple-system, sans-serif", color="#E2E8F0", size=12),
        hoverlabel=dict(bgcolor="#0F172A", bordercolor="#38BDF8", font_color="#F8FAFC"),
    )
    return fig


def build_problems_chart(df: pd.DataFrame) -> go.Figure:
    counts = (
        df["problem"]
        .value_counts()
        .head(10)
        .rename_axis("problem")
        .reset_index(name="count")
    )
    counts = counts.sort_values("count", ascending=True)
    fig = px.bar(
        counts,
        x="count",
        y="problem",
        orientation="h",
        text="count",
        color="count",
        color_continuous_scale=["#7C3AED", "#06B6D4", "#22D3EE"],
    )
    fig.update_traces(
        textposition="outside",
        cliponaxis=False,
        hovertemplate="<b>%{y}</b><br>Repairs: %{x:,}<extra></extra>",
    )
    fig.update_layout(
        coloraxis_showscale=False,
        xaxis=dict(title="Repair Count", showgrid=True, gridcolor="rgba(148, 163, 184, 0.12)", zeroline=False),
        yaxis=dict(title="", automargin=True, showgrid=False),
    )
    return _apply_dark_layout(fig)


def build_outcomes_chart(df: pd.DataFrame) -> go.Figure:
    counts = df["repair_status"].value_counts().rename_axis("status").reset_index(name="count")
    total = int(counts["count"].sum())
    succeeded = int((df["repair_status"] == "Succeeded").sum())
    success_rate = (succeeded / total * 100) if total > 0 else 0.0

    colors = [OUTCOME_COLORS.get(str(s), "#38BDF8") for s in counts["status"]]
    fig = go.Figure(
        data=[
            go.Pie(
                labels=counts["status"],
                values=counts["count"],
                hole=0.60,
                marker=dict(colors=colors, line=dict(color="#0B1120", width=2)),
                textinfo="percent+label",
                textposition="outside",
                automargin=True,
                hovertemplate="<b>%{label}</b><br>Count: %{value:,}<br>Share: %{percent}<extra></extra>",
            )
        ]
    )
    fig.update_layout(
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=-0.16, xanchor="center", x=0.5),
        annotations=[
            dict(
                text=f"<b>{success_rate:.1f}%</b><br><span style='font-size:11px;color:#94A3B8'>Succeeded</span>",
                x=0.5,
                y=0.5,
                font=dict(size=20, color="#F8FAFC"),
                showarrow=False,
            )
        ],
    )
    return _apply_dark_layout(fig)


def build_barriers_chart(df: pd.DataFrame) -> tuple[go.Figure | None, int]:
    real_barriers = df.loc[~df["repair_barrier"].map(_is_benign_barrier), "repair_barrier"]
    benign_count = len(df) - len(real_barriers)
    if real_barriers.empty:
        return None, benign_count

    counts = (
        real_barriers.value_counts()
        .head(10)
        .rename_axis("barrier")
        .reset_index(name="count")
        .sort_values("count", ascending=True)
    )
    fig = px.bar(
        counts,
        x="count",
        y="barrier",
        orientation="h",
        text="count",
        color="count",
        color_continuous_scale=["#F59E0B", "#FB7185", "#F43F5E"],
    )
    fig.update_traces(
        textposition="outside",
        cliponaxis=False,
        hovertemplate="<b>%{y}</b><br>Reported Cases: %{x:,}<extra></extra>",
    )
    fig.update_layout(
        coloraxis_showscale=False,
        xaxis=dict(title="Obstacle Reports", showgrid=True, gridcolor="rgba(148, 163, 184, 0.12)", zeroline=False),
        yaxis=dict(title="", automargin=True, showgrid=False),
    )
    return _apply_dark_layout(fig), benign_count


def build_trends_chart(df: pd.DataFrame, capabilities: dict[str, bool]) -> go.Figure | None:
    if not capabilities["date"] and not capabilities["year"]:
        return None

    work = df.copy()
    work["_succeeded"] = (work["repair_status"] == "Succeeded").astype(int)

    if capabilities["date"] and work["repair_date"].notna().sum() >= 2:
        valid = work.dropna(subset=["repair_date"]).copy()
        span_days = (valid["repair_date"].max() - valid["repair_date"].min()).days
        freq = "Q" if span_days > 730 else "M"
        valid["_period"] = valid["repair_date"].dt.to_period(freq).dt.to_timestamp()
        agg = (
            valid.groupby("_period", as_index=False)
            .agg(volume=("_succeeded", "size"), success_rate=("_succeeded", "mean"))
            .sort_values("_period")
        )
        x_vals = agg["_period"]
        x_title = "Quarter" if freq == "Q" else "Month"
    elif capabilities["year"] and work["year"].notna().any():
        valid = work.dropna(subset=["year"]).copy()
        agg = (
            valid.groupby("year", as_index=False)
            .agg(volume=("_succeeded", "size"), success_rate=("_succeeded", "mean"))
            .sort_values("year")
        )
        x_vals = agg["year"].astype(str)
        x_title = "Year"
    else:
        return None

    if agg.empty:
        return None

    agg["success_pct"] = agg["success_rate"] * 100

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=x_vals,
            y=agg["volume"],
            name="Repair Volume",
            marker=dict(color="rgba(168, 85, 247, 0.38)", line=dict(color="#A855F7", width=1.2)),
            hovertemplate="<b>%{x}</b><br>Repairs: %{y:,}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=x_vals,
            y=agg["success_pct"],
            name="Success Rate (%)",
            yaxis="y2",
            mode="lines+markers",
            line=dict(color="#10B981", width=2.8),
            marker=dict(size=6, color="#34D399"),
            hovertemplate="<b>%{x}</b><br>Success Rate: %{y:.1f}%<extra></extra>",
        )
    )
    fig.update_layout(
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        xaxis=dict(title=x_title, showgrid=False),
        yaxis=dict(
            title="Repair Volume",
            showgrid=True,
            gridcolor="rgba(148, 163, 184, 0.12)",
            zeroline=False,
        ),
        yaxis2=dict(
            title="Success Rate (%)",
            overlaying="y",
            side="right",
            range=[0, 105],
            showgrid=False,
            zeroline=False,
        ),
    )
    return _apply_dark_layout(fig)


# ---------------------------------------------------------------------------
# Sidebar Filter State Management
# ---------------------------------------------------------------------------
def _reset_filter_state(defaults: dict[str, Any]) -> None:
    for key, val in defaults.items():
        st.session_state[key] = val


def apply_sidebar_filters(
    df: pd.DataFrame, capabilities: dict[str, bool], dataset_sig: str
) -> pd.DataFrame:
    """Render sidebar filters, active count indicator, and return filtered DataFrame."""
    st.sidebar.markdown("### Filters")

    cat_options = sorted(df["device_category"].dropna().unique().tolist()) if capabilities["category"] else []
    brand_options = sorted(df["brand"].dropna().unique().tolist()) if capabilities["brand"] else []
    status_options = sorted(df["repair_status"].dropna().unique().tolist()) if capabilities["status"] else []
    barrier_options = sorted(df["repair_barrier"].dropna().unique().tolist()) if capabilities["barrier"] else []

    valid_years = (
        sorted(df["year"].dropna().astype(int).unique().tolist())
        if capabilities["year"] and df["year"].notna().any()
        else []
    )

    defaults: dict[str, Any] = {
        "flt_categories": cat_options,
        "flt_brands": brand_options,
        "flt_statuses": status_options,
        "flt_barriers": barrier_options,
    }
    if len(valid_years) >= 2:
        defaults["flt_years"] = (min(valid_years), max(valid_years))

    # Re-initialize filter defaults cleanly whenever the underlying dataset changes
    if st.session_state.get("_active_dataset_sig") != dataset_sig:
        _reset_filter_state(defaults)
        st.session_state["_active_dataset_sig"] = dataset_sig

    st.sidebar.button(
        "Reset All Filters",
        on_click=_reset_filter_state,
        args=(defaults,),
        **_stretch_kwargs(st.sidebar.button),
    )

    selected_cats = (
        st.sidebar.multiselect("Device Category", options=cat_options, key="flt_categories")
        if capabilities["category"]
        else []
    )
    scoped_brand_options = (
        sorted(df.loc[df["device_category"].isin(selected_cats), "brand"].dropna().unique().tolist())
        if capabilities["brand"] and capabilities["category"] and selected_cats
        else brand_options
    )
    if capabilities["brand"] and "flt_brands" in st.session_state:
        prev_cats = st.session_state.get("_prev_cats")
        if prev_cats != selected_cats:
            st.session_state["flt_brands"] = [b for b in scoped_brand_options if b in st.session_state["flt_brands"]] or scoped_brand_options
            st.session_state["_prev_cats"] = list(selected_cats)
        else:
            st.session_state["flt_brands"] = [b for b in st.session_state["flt_brands"] if b in scoped_brand_options]
    selected_brands = (
        st.sidebar.multiselect("Device Brand", options=scoped_brand_options, key="flt_brands")
        if capabilities["brand"]
        else []
    )
    selected_statuses = (
        st.sidebar.multiselect("Repair Outcome", options=status_options, key="flt_statuses")
        if capabilities["status"]
        else []
    )
    selected_barriers = (
        st.sidebar.multiselect("Repair Barrier", options=barrier_options, key="flt_barriers")
        if capabilities["barrier"]
        else []
    )

    year_range: tuple[int, int] | None = None
    if len(valid_years) >= 2:
        year_range = st.sidebar.slider(
            "Year Range",
            min_value=min(valid_years),
            max_value=max(valid_years),
            key="flt_years",
        )
    elif len(valid_years) == 1:
        st.sidebar.caption(f"Year in dataset: **{valid_years[0]}**")

    filtered = df.copy()
    if capabilities["category"]:
        filtered = filtered[filtered["device_category"].isin(selected_cats)]
    if capabilities["brand"]:
        filtered = filtered[filtered["brand"].isin(selected_brands)]
    if capabilities["status"]:
        filtered = filtered[filtered["repair_status"].isin(selected_statuses)]
    if capabilities["barrier"]:
        filtered = filtered[filtered["repair_barrier"].isin(selected_barriers)]
    if year_range is not None and capabilities["year"]:
        filtered = filtered[filtered["year"].between(year_range[0], year_range[1], inclusive="both")]

    total_count = len(df)
    shown_count = len(filtered)
    pct = (shown_count / total_count * 100) if total_count > 0 else 0.0
    st.sidebar.markdown(
        f"""
        <div class="sidebar-counter">
            Showing <strong>{shown_count:,}</strong> of <strong>{total_count:,}</strong> records ({pct:.1f}%)
        </div>
        """,
        unsafe_allow_html=True,
    )
    return filtered


# ---------------------------------------------------------------------------
# KPI Cards & Main Application
# ---------------------------------------------------------------------------
def _render_kpi_card(label: str, value: str, subtext: str, small_value: bool = False) -> None:
    value_cls = "kpi-value-sm" if small_value else "kpi-value"
    st.markdown(
        f"""
        <div class="kpi-card">
            <div>
                <div class="kpi-label">{html.escape(label)}</div>
                <div class="{value_cls}">{html.escape(value)}</div>
            </div>
            <div class="kpi-sub">{html.escape(subtext)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    inject_custom_css()

    st.sidebar.markdown("## Control Panel")
    source_choice = st.sidebar.radio(
        "Data Source",
        options=["Project Dataset", "Upload CSV", "Mock Data (Demo)"],
        index=0,
    )

    uploaded_file = None
    if source_choice == "Upload CSV":
        uploaded_file = st.sidebar.file_uploader("Upload Repair CSV", type=["csv"])

    raw_df: pd.DataFrame | None = None
    mode = "demo"
    source_label = "Mock Data"
    notice_msg: str | None = None
    dataset_sig = "mock"

    if source_choice == "Upload CSV":
        if uploaded_file is not None:
            try:
                raw_df = read_uploaded_csv(uploaded_file.getvalue())
                mode = "csv"
                source_label = f"Uploaded CSV · {uploaded_file.name}"
                dataset_sig = f"csv:{uploaded_file.name}:{uploaded_file.size}"
            except Exception as exc:
                st.error(f"Could not parse uploaded CSV: {exc}")
                return
        else:
            mode = "awaiting_csv"
            source_label = "Awaiting CSV Upload"
    elif source_choice == "Project Dataset":
        loaded_df, loaded_label, notice_msg = load_project_dataset()
        if loaded_df is not None:
            raw_df = loaded_df
            mode = "live"
            source_label = loaded_label
            dataset_sig = f"live:{loaded_label}:{len(loaded_df)}:{list(loaded_df.columns)}"
        else:
            raw_df = get_mock_data()
            mode = "demo"
            source_label = "Mock Data (Demo)"
            dataset_sig = "mock:fallback"
    else:
        raw_df = get_mock_data()
        mode = "demo"
        source_label = "Mock Data (Demo)"
        dataset_sig = "mock:manual"

    # Header
    if mode == "live":
        badge_cls, badge_text = "ri-badge-live", f"● {source_label}"
    elif mode == "csv":
        badge_cls, badge_text = "ri-badge-csv", f"● {source_label}"
    else:
        badge_cls, badge_text = "ri-badge-demo", f"● {source_label}"

    st.markdown(
        f"""
        <div class="ri-header">
            <div>
                <h1 class="ri-title">Repairability Intelligence</h1>
                <p class="ri-subtitle">Interactive analytics for electronics failure modes, repair outcomes, and systemic barriers</p>
            </div>
            <span class="ri-badge {badge_cls}">{html.escape(badge_text)}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if mode == "awaiting_csv":
        st.info("Upload a repair CSV file in the sidebar to analyze it, or switch back to Project Dataset / Mock Data.")
        return

    if mode == "demo":
        st.markdown(
            """
            <div class="demo-banner">
                <span>⚠️</span>
                <span><strong>Demo Mode:</strong> Showing mock repair data until <code>data_processor.py</code> / dataset is connected.</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if notice_msg:
            st.caption(f"Integration note: {notice_msg}")

    if raw_df is None or raw_df.empty:
        st.warning("The selected dataset contains 0 rows.")
        return

    normalized_df, capabilities = normalize_repair_dataframe(raw_df)
    filtered_df = apply_sidebar_filters(normalized_df, capabilities, dataset_sig)

    # Global Search Bar
    search_query = st.text_input(
        "Search repairs",
        placeholder="Search by brand (Apple, Samsung, Dell, Sony...), category (Smartphone, Laptop, Headphones...), fault or obstacle...",
        label_visibility="collapsed",
        key="global_search_input",
    ).strip()

    if search_query:
        q_lower = search_query.lower()
        search_cols = [c for c in ["brand", "device_category", "problem", "repair_barrier", "repair_status", "repair_id"] if c in filtered_df.columns]
        mask = filtered_df[search_cols].astype(str).apply(lambda row: row.str.lower().str.contains(q_lower, regex=False).any(), axis=1)
        filtered_df = filtered_df[mask]
        st.markdown(
            f'<div style="font-size:0.83rem; color:#94A3B8; margin:-0.4rem 0 0.8rem 0.2rem;">Filtering for <strong style="color:#38BDF8;">"{html.escape(search_query)}"</strong> &bull; {len(filtered_df):,} of {len(normalized_df):,} records match</div>',
            unsafe_allow_html=True,
        )

    # KPI Metric Row
    total_filtered = len(filtered_df)
    total_all = len(normalized_df)

    if total_filtered > 0 and capabilities["status"]:
        succeeded_cnt = int((filtered_df["repair_status"] == "Succeeded").sum())
        success_rate_str = f"{(succeeded_cnt / total_filtered) * 100:.1f}%"
        success_sub = f"{succeeded_cnt:,} of {total_filtered:,} repairs fixed"
    else:
        success_rate_str = "N/A" if not capabilities["status"] else "0.0%"
        success_sub = "Status column unavailable" if not capabilities["status"] else "No matching records"

    if total_filtered > 0 and capabilities["problem"]:
        prob_counts = filtered_df["problem"].value_counts()
        top_fault = str(prob_counts.idxmax())
        top_fault_cnt = int(prob_counts.iloc[0])
        top_fault_sub = f"{top_fault_cnt:,} cases ({(top_fault_cnt / total_filtered) * 100:.1f}%)"
    else:
        top_fault = "N/A"
        top_fault_sub = "Fault column unavailable" if not capabilities["problem"] else "No matching records"

    if total_filtered > 0 and capabilities["barrier"]:
        real_barriers = filtered_df.loc[~filtered_df["repair_barrier"].map(_is_benign_barrier), "repair_barrier"]
        if not real_barriers.empty:
            b_counts = real_barriers.value_counts()
            top_barrier = str(b_counts.idxmax())
            top_barrier_cnt = int(b_counts.iloc[0])
            top_barrier_sub = f"{top_barrier_cnt:,} obstacle reports"
        else:
            top_barrier = "None Reported"
            top_barrier_sub = "No repair obstacles logged"
    else:
        top_barrier = "N/A"
        top_barrier_sub = "Barrier column unavailable" if not capabilities["barrier"] else "No matching records"

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        _render_kpi_card(
            "Total Recorded Repairs",
            f"{total_filtered:,}",
            f"Of {total_all:,} total dataset records",
        )
    with k2:
        _render_kpi_card("Repair Success Rate", success_rate_str, success_sub)
    with k3:
        _render_kpi_card("Top Reported Fault", top_fault, top_fault_sub, small_value=len(top_fault) > 16)
    with k4:
        _render_kpi_card("#1 Repair Barrier", top_barrier, top_barrier_sub, small_value=len(top_barrier) > 16)

    st.markdown("<div style='height: 0.9rem;'></div>", unsafe_allow_html=True)

    if filtered_df.empty:
        st.warning("No repair records match your active sidebar filters. Reset filters or broaden your selection.")
        return

    # 2x2 Interactive Charts Grid
    plotly_stretch = _stretch_kwargs(st.plotly_chart)
    plotly_config = {"displaylogo": False}

    row1_left, row1_right = st.columns(2, gap="medium")
    with row1_left:
        st.markdown('<div class="section-heading">Common Problems / Faults (Top 10)</div>', unsafe_allow_html=True)
        if capabilities["problem"]:
            st.plotly_chart(build_problems_chart(filtered_df), config=plotly_config, **plotly_stretch)
        else:
            st.info("No problem/fault column detected in this dataset.")

    with row1_right:
        st.markdown('<div class="section-heading">Repair Outcomes Breakdown</div>', unsafe_allow_html=True)
        if capabilities["status"]:
            st.plotly_chart(build_outcomes_chart(filtered_df), config=plotly_config, **plotly_stretch)
        else:
            st.info("No repair status/outcome column detected in this dataset.")

    row2_left, row2_right = st.columns(2, gap="medium")
    with row2_left:
        st.markdown('<div class="section-heading">Common Repair Barriers</div>', unsafe_allow_html=True)
        if capabilities["barrier"]:
            barriers_fig, benign_cnt = build_barriers_chart(filtered_df)
            if barriers_fig is not None:
                st.plotly_chart(barriers_fig, config=plotly_config, **plotly_stretch)
                if benign_cnt > 0:
                    st.caption(f"Excluded {benign_cnt:,} records with no reported barrier.")
            else:
                st.info("All filtered records report smooth repairs with no repair barriers.")
        else:
            st.info("No repair barrier column detected in this dataset.")

    with row2_right:
        st.markdown('<div class="section-heading">Repair Trends Over Time</div>', unsafe_allow_html=True)
        trends_fig = build_trends_chart(filtered_df, capabilities)
        if trends_fig is not None:
            st.plotly_chart(trends_fig, config=plotly_config, **plotly_stretch)
        else:
            st.info("No date or year column detected in this dataset — time-series trend chart is hidden.")

    # Member 3 Integration: Key Insights & Recommendations
    st.markdown("---")
    insights_list, insights_source = get_insights_payload(filtered_df, capabilities)
    st.markdown(
        f'<div class="section-heading">Key Insights & Recommendations '
        f'<span style="font-size:0.78rem;font-weight:500;color:#94A3B8;">· {html.escape(insights_source)}</span></div>',
        unsafe_allow_html=True,
    )
    for insight in insights_list:
        tone = insight.get("tone", "info")
        tone_cls = f"tone-{tone}" if tone in {"positive", "warning", "alert"} else ""
        st.markdown(
            f"""
            <div class="insight-card {tone_cls}">
                <div class="insight-title">{html.escape(insight["title"])}</div>
                <div class="insight-detail">{html.escape(insight["detail"])}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Data Explorer & Export
    with st.expander("Data Explorer & Filtered CSV Export", expanded=False):
        display_df = filtered_df.copy()
        if "repair_date" in display_df.columns and pd.api.types.is_datetime64_any_dtype(display_df["repair_date"]):
            display_df["repair_date"] = display_df["repair_date"].dt.strftime("%Y-%m-%d").fillna("")

        st.dataframe(display_df, hide_index=True, **_stretch_kwargs(st.dataframe))

        csv_bytes = display_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Download Filtered CSV",
            data=csv_bytes,
            file_name="repairability_filtered.csv",
            mime="text/csv",
        )


if __name__ == "__main__":
    main()
