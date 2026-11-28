"""Open Repair Alliance ORDS v0.3 cleaning and analytics for the Repairability Intelligence Engine."""
from pathlib import Path
import re
import pandas as pd

ROOT = Path(__file__).resolve().parent
DEFAULT_DATA_PATH = ROOT / "data" / "OpenRepairData_v0.3_aggregate_202607_eee.csv"

ALIASES = {
    "id": ["id", "record_id", "id_ords"], "data_provider": ["data_provider", "provider"],
    "country": ["country"], "partner_product_category": ["partner_product_category", "partner_category"],
    "product_category": ["product_category", "category", "item_category"],
    "product_category_id": ["product_category_id", "category_id"],
    "brand": ["brand", "manufacturer"], "year_of_manufacture": ["year_of_manufacture", "manufacture_year"],
    "product_age": ["product_age", "age"], "problem": ["problem", "fault", "issue", "problem_description"],
    "repair_status": ["repair_status", "repair_outcome", "status"],
    "repair_barrier_if_end_of_life": ["repair_barrier_if_end_of_life", "repair_barrier", "barrier"],
    "group_identifier": ["group_identifier", "group_id"], "event_date": ["event_date", "repair_date", "date"],
    "record_date": ["record_date", "updated_date"],
}
STATUS_CODES = {"0": "Unknown", "1": "Fixed", "2": "Repairable", "3": "End of life"}
BARRIER_CODES = {
    "1": "Spare parts not available", "2": "Spare parts too expensive",
    "3": "No way to open product", "4": "Repair information not available",
    "5": "Lack of equipment", "6": "Item too worn out",
}

def _clean_text(value):
    if pd.isna(value):
        return pd.NA
    value = re.sub(r"\s+", " ", str(value)).strip()
    return pd.NA if not value or value.lower() in {"nan", "none", "null", "n/a", "na"} else value

def _resolve_columns(df):
    lookup = {str(c).strip().lower(): c for c in df.columns}
    rename = {}
    for canonical, aliases in ALIASES.items():
        for alias in aliases:
            if alias in lookup:
                rename[lookup[alias]] = canonical
                break
    return df.rename(columns=rename).copy()

def _numeric_code_key(value):
    """Normalize CSV numeric codes such as 1, 1.0 and '1.0' to '1'."""
    key = str(value).strip().lower()
    return re.sub(r"^(\\d+)\\.0+$", r"\\1", key)


def _status(value):
    value = _clean_text(value)
    if pd.isna(value):
        return "Missing information"
    key = _numeric_code_key(value)
    mapping = {
        "fixed": "Fixed", "repaired": "Fixed", "repair successful": "Fixed",
        "repairable": "Repairable", "repairable - not fixed": "Repairable",
        "repairable, not completed": "Repairable",
        "repairable - not completed": "Repairable",
        "repairable not completed": "Repairable",
        "not completed": "Repairable",
        "end of life": "End of life", "end-of-life": "End of life", "end-of-life (not repaired)": "End of life",
        "eol": "End of life", "not repairable": "End of life",
        "unknown": "Unknown", "not known": "Unknown", "missing information": "Missing information",
    }
    return STATUS_CODES.get(key, mapping.get(key, value))

def _barrier(value):
    value = _clean_text(value)
    if pd.isna(value):
        return pd.NA
    return BARRIER_CODES.get(_numeric_code_key(value), value)

def clean_data(df, deduplicate=True):
    """Clean an ORDS DataFrame while preserving unknown and missing values."""
    if not isinstance(df, pd.DataFrame):
        raise TypeError("df must be a pandas DataFrame")
    out = _resolve_columns(df)
    for col in ALIASES:
        if col not in out:
            out[col] = pd.NA
    text_cols = ["id", "data_provider", "country", "partner_product_category", "product_category",
                 "brand", "problem", "repair_barrier_if_end_of_life", "group_identifier"]
    for col in text_cols:
        out[col] = out[col].map(_clean_text)
    for col in ("product_category", "partner_product_category"):
        out[col] = out[col].map(lambda x: x.title() if not pd.isna(x) else pd.NA)
    out["brand"] = out["brand"].map(
        lambda x: x.upper() if isinstance(x, str) and len(x) <= 4 else
        (x.title() if isinstance(x, str) else pd.NA))
    out["repair_status_raw"] = out["repair_status"].map(_clean_text)
    out["repair_status"] = out["repair_status"].map(_status)
    out["repair_barrier"] = out["repair_barrier_if_end_of_life"].map(_barrier)
    out["problem_normalized"] = out["problem"].map(
        lambda x: x.lower() if isinstance(x, str) else pd.NA)
    for col in ("event_date", "record_date"):
        out[col] = pd.to_datetime(out[col], errors="coerce")
    for col in ("year_of_manufacture", "product_age"):
        out[col] = pd.to_numeric(out[col], errors="coerce")
    status = out["repair_status"].astype("string").str.lower()
    out["outcome_group"] = "Unknown"
    out.loc[status.eq("fixed").fillna(False), "outcome_group"] = "Successful repair"
    out.loc[status.eq("end of life").fillna(False), "outcome_group"] = "Unsuccessful repair"
    out.loc[status.eq("repairable").fillna(False), "outcome_group"] = "Repairable, not completed"
    out.loc[status.eq("missing information").fillna(False), "outcome_group"] = "Missing information"
    if deduplicate:
        identified_mask = out["id"].notna() & out["data_provider"].notna()
        identified = out.loc[identified_mask].drop_duplicates(["data_provider", "id"])
        unidentified = out.loc[~identified_mask].drop_duplicates()
        out = pd.concat([identified, unidentified]).sort_index()
    return out.reset_index(drop=True)

def load_data(path=None, include_non_eee=False, deduplicate=True):
    """Load the EEE dataset; optionally combine the matching non-EEE export."""
    if include_non_eee and path:
        raise ValueError("Pass path=None when include_non_eee=True.")
    if include_non_eee:
        paths = [DEFAULT_DATA_PATH, ROOT / "data" / "OpenRepairData_v0.3_aggregate_202607_non-eee.csv"]
        missing = [str(p) for p in paths if not p.exists()]
        if missing:
            raise FileNotFoundError("Missing dataset file(s): " + ", ".join(missing))
        raw = pd.concat([pd.read_csv(p, low_memory=False) for p in paths], ignore_index=True)
    else:
        source = Path(path) if path else DEFAULT_DATA_PATH
        if not source.exists():
            raise FileNotFoundError(f"Dataset not found: {source}. See data/README.md.")
        raw = pd.read_csv(source, low_memory=False)
    return clean_data(raw, deduplicate=deduplicate)

def get_categories(df):
    return sorted(df["product_category"].dropna().astype(str).unique().tolist())

def get_category_data(df, category):
    if not category:
        return df.copy()
    mask = df["product_category"].astype("string").str.casefold().eq(str(category).casefold())
    return df.loc[mask.fillna(False)].copy()

def _subset(df, category=None):
    return get_category_data(df, category) if category else df

def get_summary_stats(df, category=None):
    d = _subset(df, category)
    counts = d["outcome_group"].value_counts()
    fixed = int(counts.get("Successful repair", 0))
    unsuccessful = int(counts.get("Unsuccessful repair", 0))
    repairable = int(counts.get("Repairable, not completed", 0))
    unknown = int(counts.get("Unknown", 0))
    missing = int(counts.get("Missing information", 0))
    conclusive = fixed + unsuccessful
    return {
        "total_records": int(len(d)), "successful_repairs": fixed,
        "unsuccessful_repairs": unsuccessful, "repairable_not_completed": repairable,
        "unknown_outcomes": unknown, "missing_outcomes": missing,
        "conclusive_outcomes": conclusive,
        "success_rate_pct": round(100 * fixed / conclusive, 2) if conclusive else None,
        "success_rate_denominator": "Fixed + End of life; excludes Repairable, Unknown and Missing",
        "category_filter": category,
    }

def get_common_faults(df, category=None, limit=10):
    values = _subset(df, category)["problem_normalized"].dropna()
    result = values.value_counts().head(limit).rename_axis("problem").reset_index(name="count")
    result["percent_of_records_with_problem"] = (
        (100 * result["count"] / len(values)).round(2) if len(values) else pd.Series(dtype=float))
    return result

def get_repair_outcomes(df, category=None):
    order = ["Successful repair", "Unsuccessful repair", "Repairable, not completed", "Unknown", "Missing information"]
    counts = _subset(df, category)["outcome_group"].value_counts().reindex(order, fill_value=0)
    total = len(_subset(df, category))
    return pd.DataFrame({"outcome": order, "count": counts.values.astype(int),
        "percent_of_all_records": [round(100 * int(v) / total, 2) if total else None for v in counts.values]})

def get_repair_barriers(df, category=None, limit=None):
    values = _subset(df, category)["repair_barrier"].dropna()
    counts = values.value_counts()
    if limit:
        counts = counts.head(limit)
    total = len(values)
    return pd.DataFrame({"barrier": counts.index.astype(str), "count": counts.values.astype(int),
        "percent_of_records_with_barrier": [round(100 * int(v) / total, 2) if total else None for v in counts.values]})

def get_category_stats(df):
    rows = []
    for category, group in df.groupby("product_category", dropna=False):
        rows.append({"category": category if not pd.isna(category) else "Missing category", **get_summary_stats(group)})
    return pd.DataFrame(rows).sort_values("total_records", ascending=False).reset_index(drop=True)

def get_brand_stats(df, min_records=20):
    rows = []
    for brand, group in df[df["brand"].notna()].groupby("brand"):
        if len(group) >= min_records:
            rows.append({"brand": brand, **get_summary_stats(group)})
    if not rows:
        return pd.DataFrame(columns=["brand", "total_records", "successful_repairs",
                                     "unsuccessful_repairs", "success_rate_pct", "conclusive_outcomes"])
    return pd.DataFrame(rows).sort_values("total_records", ascending=False).reset_index(drop=True)

def get_time_trends(df, frequency="Y"):
    d = df[df["event_date"].notna()].copy()
    if d.empty:
        return pd.DataFrame(columns=["period", "total_records", "successful_repairs",
            "unsuccessful_repairs", "conclusive_outcomes", "success_rate_pct"])
    d["period"] = d["event_date"].dt.to_period(frequency).astype(str)
    rows = []
    for period, group in d.groupby("period"):
        stats = get_summary_stats(group)
        rows.append({"period": period, **{k: stats[k] for k in (
            "total_records", "successful_repairs", "unsuccessful_repairs",
            "conclusive_outcomes", "success_rate_pct")}})
    return pd.DataFrame(rows).sort_values("period").reset_index(drop=True)

if __name__ == "__main__":
    frame = load_data()
    print("Summary:", get_summary_stats(frame))
    print(get_category_stats(frame).head(10).to_string(index=False))
