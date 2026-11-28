"""Cleaning and descriptive analytics for Open Repair Alliance ORDS v0.3."""
from __future__ import annotations

from pathlib import Path
import re
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"

# Compressed dataset filenames
EEE_FILENAME = "OpenRepairData_v0.3_aggregate_202607_eee.csv.gz"
NON_EEE_FILENAME = "OpenRepairData_v0.3_aggregate_202607_non-eee.csv.gz"

DEFAULT_DATA_PATH = DATA_DIR / EEE_FILENAME

ORDS_COLUMNS = (
    "id", "data_provider", "country", "partner_product_category",
    "product_category", "product_category_id", "brand", "year_of_manufacture",
    "product_age", "repair_status", "repair_barrier_if_end_of_life",
    "group_identifier", "event_date", "problem",
)

REQUIRED_COLUMNS = ("id", "data_provider", "repair_status", "product_category")

STATUS_VALUES = {
    v.casefold(): v
    for v in ("Fixed", "Repairable", "End of life", "Unknown")
}

BARRIER_VALUES = {
    v.casefold(): v
    for v in (
        "Spare parts not available",
        "Spare parts too expensive",
        "No way to open product",
        "Repair information not available",
        "Lack of equipment",
        "Product too worn out",
    )
}


def _clean_text(value):
    if pd.isna(value):
        return pd.NA

    value = re.sub(r"\s+", " ", str(value)).strip()

    if not value or value.casefold() in {
        "nan", "none", "null", "n/a", "na"
    }:
        return pd.NA

    return value


def _enum(value, mapping):
    value = _clean_text(value)

    if pd.isna(value):
        return pd.NA

    return mapping.get(value.casefold(), value)


def clean_data(df: pd.DataFrame, deduplicate: bool = True) -> pd.DataFrame:
    """Clean ORDS fields, preserve unfamiliar enum values and add outcome groups."""

    if not isinstance(df, pd.DataFrame):
        raise TypeError("df must be a pandas DataFrame")

    out = df.copy()
    out.columns = [str(c).strip() for c in out.columns]
    out = out.loc[:, ~out.columns.duplicated()].copy()

    for column in ORDS_COLUMNS:
        if column not in out:
            out[column] = pd.NA

    extra = [c for c in out.columns if c not in ORDS_COLUMNS]
    out = out[list(ORDS_COLUMNS) + extra]

    text_cols = (
        "id", "data_provider", "country", "partner_product_category",
        "product_category", "brand", "repair_status",
        "repair_barrier_if_end_of_life", "group_identifier", "problem",
    )

    for column in text_cols:
        out[column] = out[column].map(_clean_text)

    # Treat the literal brand value "Unknown" as missing.
    out["brand"] = out["brand"].map(
        lambda value: (
            pd.NA
            if isinstance(value, str) and value.casefold() == "unknown"
            else value
        )
    )

    out["country"] = out["country"].str.upper()

    out["repair_status_raw"] = out["repair_status"].copy()

    out["repair_status"] = out["repair_status"].map(
        lambda value: _enum(value, STATUS_VALUES)
    )

    out["repair_barrier"] = out["repair_barrier_if_end_of_life"].map(
        lambda value: _enum(value, BARRIER_VALUES)
    )

    out["problem_normalized"] = out["problem"].map(
        lambda value: value.casefold()
        if isinstance(value, str)
        else pd.NA
    )

    out["product_category_id"] = pd.to_numeric(
        out["product_category_id"], errors="coerce"
    ).astype("Int64")

    out["year_of_manufacture"] = pd.to_numeric(
        out["year_of_manufacture"], errors="coerce"
    ).astype("Int64")

    out["product_age"] = pd.to_numeric(
        out["product_age"], errors="coerce"
    )

    out["event_date"] = pd.to_datetime(
        out["event_date"], errors="coerce"
    )

    status = out["repair_status"].astype("string")

    outcome = pd.Series(
        "Unrecognized status",
        index=out.index,
        dtype="string"
    )

    outcome.loc[status.eq("Fixed").fillna(False)] = "Successful repair"
    outcome.loc[status.eq("Repairable").fillna(False)] = "Repairable, not completed"
    outcome.loc[status.eq("End of life").fillna(False)] = "Unsuccessful repair"
    outcome.loc[status.eq("Unknown").fillna(False)] = "Unknown"
    outcome.loc[status.isna()] = "Missing information"

    out["outcome_group"] = outcome

    if deduplicate:
        has_id = out["id"].notna()

        with_id = out.loc[has_id].drop_duplicates(
            subset=["id"], keep="first"
        )

        without_id = out.loc[~has_id].drop_duplicates(keep="first")

        out = pd.concat([with_id, without_id]).sort_index()

    return out.reset_index(drop=True)


def _read_csv(path: Path) -> pd.DataFrame:
    """Read normal or compressed CSV files."""

    if not path.is_file():
        raise FileNotFoundError(
            f"Dataset not found: {path}. Check the data folder."
        )

    # compression='infer' automatically detects .gz files.
    frame = pd.read_csv(
        path,
        compression="infer",
        low_memory=False
    )

    missing = [
        column for column in REQUIRED_COLUMNS
        if column not in frame.columns
    ]

    if missing:
        raise ValueError(
            f"{path.name} is not a supported ORDS v0.3 export; "
            f"missing: {', '.join(missing)}"
        )

    return frame


def load_data(
    path=None,
    include_non_eee: bool = False,
    deduplicate: bool = True
) -> pd.DataFrame:
    """Load EEE data, or both official CSVs from one directory."""

    if include_non_eee:
        directory = DATA_DIR if path is None else (
            Path(path) if Path(path).is_dir() else Path(path).parent
        )

        raw = pd.concat(
            [
                _read_csv(directory / EEE_FILENAME),
                _read_csv(directory / NON_EEE_FILENAME),
            ],
            ignore_index=True
        )

    else:
        raw = _read_csv(
            Path(path) if path is not None else DEFAULT_DATA_PATH
        )

    return clean_data(raw, deduplicate=deduplicate)


def get_categories(df):
    return sorted(
        df["product_category"].dropna().astype(str).unique().tolist()
    )


def get_category_data(df, category):
    if category is None:
        return df.copy()

    mask = (
        df["product_category"]
        .astype("string")
        .str.casefold()
        .eq(str(category).strip().casefold())
    )

    return df.loc[mask.fillna(False)].copy()


def _subset(df, category=None):
    return get_category_data(df, category) if category is not None else df


def get_summary_stats(df, category=None):
    data = _subset(df, category)

    counts = data["outcome_group"].value_counts()

    fixed = int(counts.get("Successful repair", 0))
    unsuccessful = int(counts.get("Unsuccessful repair", 0))

    conclusive = fixed + unsuccessful

    return {
        "total_records": int(len(data)),
        "successful_repairs": fixed,
        "unsuccessful_repairs": unsuccessful,
        "repairable_not_completed": int(
            counts.get("Repairable, not completed", 0)
        ),
        "unknown_outcomes": int(counts.get("Unknown", 0)),
        "missing_outcomes": int(
            counts.get("Missing information", 0)
        ),
        "unrecognized_outcomes": int(
            counts.get("Unrecognized status", 0)
        ),
        "conclusive_outcomes": conclusive,
        "success_rate_pct": (
            round(100 * fixed / conclusive, 2)
            if conclusive else None
        ),
        "success_rate_denominator": (
            "Fixed + End of life; excludes Repairable, Unknown and missing"
        ),
        "category_filter": category,
    }


def get_common_faults(df, category=None, limit=10):
    if limit is not None and limit < 1:
        raise ValueError("limit must be a positive integer or None")

    values = _subset(df, category)["problem_normalized"].dropna()

    counts = values.value_counts().head(limit)

    result = counts.rename_axis("problem").reset_index(name="count")

    result["percent_of_records_with_problem"] = (
        (100 * result["count"] / len(values)).round(2)
        if len(values)
        else pd.Series(dtype="float64")
    )

    return result


def get_repair_outcomes(df, category=None):
    order = [
        "Successful repair",
        "Unsuccessful repair",
        "Repairable, not completed",
        "Unknown",
        "Missing information",
        "Unrecognized status",
    ]

    data = _subset(df, category)

    counts = data["outcome_group"].value_counts().reindex(
        order, fill_value=0
    )

    total = len(data)

    return pd.DataFrame({
        "outcome": order,
        "count": counts.to_numpy(dtype=int),
        "percent_of_all_records": [
            round(100 * int(value) / total, 2) if total else None
            for value in counts.to_numpy()
        ],
    })


def get_repair_barriers(df, category=None, limit=None):
    if limit is not None and limit < 1:
        raise ValueError("limit must be a positive integer or None")

    values = _subset(df, category)["repair_barrier"].dropna()

    counts = values.value_counts().head(limit)

    total = len(values)

    return pd.DataFrame({
        "barrier": counts.index.astype(str),
        "count": counts.to_numpy(dtype=int),
        "percent_of_records_with_barrier": [
            round(100 * int(value) / total, 2) if total else None
            for value in counts.to_numpy()
        ],
    })


def get_category_stats(df):
    rows = []

    for category, group in df.groupby(
        "product_category", dropna=False, sort=False
    ):
        label = "Missing category" if pd.isna(category) else category

        rows.append({
            "category": label,
            **get_summary_stats(group)
        })

    if not rows:
        return pd.DataFrame(
            columns=["category", "total_records", "success_rate_pct"]
        )

    return (
        pd.DataFrame(rows)
        .sort_values("total_records", ascending=False)
        .reset_index(drop=True)
    )


def get_brand_stats(df, min_records=20):
    if min_records < 1:
        raise ValueError("min_records must be at least 1")

    rows = []

    for brand, group in df.loc[df["brand"].notna()].groupby(
        "brand", sort=False
    ):
        if len(group) >= min_records:
            rows.append({
                "brand": brand,
                **get_summary_stats(group)
            })

    if not rows:
        return pd.DataFrame(columns=[
            "brand",
            "total_records",
            "successful_repairs",
            "unsuccessful_repairs",
            "success_rate_pct",
            "conclusive_outcomes",
        ])

    return (
        pd.DataFrame(rows)
        .sort_values("total_records", ascending=False)
        .reset_index(drop=True)
    )


def get_time_trends(df, frequency="Y"):
    dated = df.loc[df["event_date"].notna()].copy()

    columns = [
        "period",
        "total_records",
        "successful_repairs",
        "unsuccessful_repairs",
        "conclusive_outcomes",
        "success_rate_pct",
    ]

    if dated.empty:
        return pd.DataFrame(columns=columns)

    try:
        dated["period"] = (
            dated["event_date"].dt.to_period(frequency).astype(str)
        )

    except ValueError as exc:
        raise ValueError(
            f"Unsupported pandas period frequency: {frequency}"
        ) from exc

    rows = []

    for period, group in dated.groupby("period", sort=True):
        stats = get_summary_stats(group)

        rows.append({
            "period": period,
            **{
                key: stats[key]
                for key in columns
                if key != "period"
            }
        })

    return pd.DataFrame(rows, columns=columns)


if __name__ == "__main__":
    frame = load_data()

    print(f"Loaded {len(frame):,} records")
    print(get_summary_stats(frame))
    print(get_category_stats(frame).head(10).to_string(index=False))
