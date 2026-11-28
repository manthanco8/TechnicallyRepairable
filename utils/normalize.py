"""Normalize ORDS and user-uploaded repair CSVs for the dashboard."""
from __future__ import annotations
import re
import pandas as pd

ALIASES = {
    "id": ["id", "record_id", "record_identifier"],
    "category": ["category", "product_category", "device_category", "device", "product", "product_type", "item_type", "type"],
    "problem": ["problem", "fault", "issue", "fault_type", "problem_type", "failure", "fault_category"],
    "status": ["status", "repair_status", "outcome", "repair_outcome", "result", "repair_result"],
    "barrier": ["barrier", "repair_barrier", "repair_barrier_if_end_of_life", "barriers", "obstacle", "repair_obstacle"],
    "date": ["date", "repair_date", "event_date", "timestamp", "created_at"],
    "year": ["year", "repair_year", "year_of_manufacture"],
}
UNKNOWN_VALUES = {"", "none", "n/a", "na", "nan", "null", "-", "?"}
NO_BARRIER_VALUES = UNKNOWN_VALUES | {"no barrier", "no", "unknown", "not applicable"}


def _snake(name: str) -> str:
    return re.sub(r"[^0-9a-z]+", "_", str(name).strip().lower()).strip("_")


def _text(value):
    if pd.isna(value):
        return pd.NA
    value = re.sub(r"\s+", " ", str(value)).strip()
    return pd.NA if value.casefold() in UNKNOWN_VALUES else value


def map_status(value) -> str:
    """Map ORDS text enums and common uploaded labels to dashboard statuses."""
    if pd.isna(value):
        return "Unknown"
    s = re.sub(r"\s+", " ", str(value)).strip().casefold()
    exact = {
        "fixed": "Repaired", "repaired": "Repaired", "repair successful": "Repaired",
        "success": "Repaired", "successful": "Repaired", "complete": "Repaired",
        "completed": "Repaired", "resolved": "Repaired", "yes": "Repaired",
        "true": "Repaired", "y": "Repaired",
        "repairable": "Repairable", "repairable not completed": "Repairable",
        "repairable - not fixed": "Repairable",
        "end of life": "Failed", "end-of-life": "Failed", "eol": "Failed",
        "not repairable": "Failed", "not fixed": "Failed", "not repaired": "Failed",
        "failed": "Failed", "failure": "Failed", "unsuccessful": "Failed",
        "no": "Failed", "false": "Failed", "n": "Failed",
        "unknown": "Unknown", "not known": "Unknown", "not recorded": "Unknown",
    }
    if s in {"1", "0"}:
        return "Unknown"
    if s in exact:
        return exact[s]
    if any(keyword in s for keyword in ("not repairable", "unrepairable", "irreparable")):
        return "Failed"
    if "repairable" in s:
        return "Repairable"
    if "partial" in s or "some" in s:
        return "Partial"
    failed_kw = ("end of life", "unrepair", "unsuccess", "not fixed", "not repair", "fail",
                 "beyond repair", "irreparable", "scrap", "abandon")
    if any(keyword in s for keyword in failed_kw):
        return "Failed"
    if any(keyword in s for keyword in ("fixed", "repaired", "success", "complete", "resolved")):
        return "Repaired"
    return "Unknown"


def normalize(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy with canonical dashboard columns.

    ORDS v0.3 statuses are text enums: Fixed, Repairable, End of life, Unknown.
    Repairable is deliberately kept separate from failed and successful outcomes.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError("df must be a pandas DataFrame")
    out = df.copy()
    out.columns = [_snake(c) for c in out.columns]
    out = out.loc[:, ~out.columns.duplicated()].copy()
    for canonical, aliases in ALIASES.items():
        if canonical not in out.columns:
            match = next((alias for alias in aliases if alias in out.columns), None)
            if match:
                out = out.rename(columns={match: canonical})
    for column in ("category", "problem", "barrier", "id"):
        if column in out.columns:
            out[column] = out[column].map(_text)
    if "status" in out.columns:
        out["status"] = out["status"].map(map_status)
    if "barrier" in out.columns:
        barrier = out["barrier"].astype("string").str.strip()
        out["barrier"] = barrier.where(
            ~barrier.str.casefold().isin(NO_BARRIER_VALUES), pd.NA
        ).astype(object)
    if "date" in out.columns:
        parsed = pd.to_datetime(out["date"], errors="coerce")
        if parsed.notna().sum() == 0 and pd.api.types.is_numeric_dtype(out["date"]):
            out["year"] = pd.to_numeric(out["date"], errors="coerce")
            out = out.drop(columns="date")
        else:
            out["date"] = parsed
            if "year" not in out.columns:
                out["year"] = parsed.dt.year
    if "year" in out.columns:
        out["year"] = pd.to_numeric(out["year"], errors="coerce").astype("Int64")
        if out["year"].notna().sum() == 0:
            out = out.drop(columns="year")
    return out.reset_index(drop=True)
