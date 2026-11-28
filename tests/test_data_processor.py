import pandas as pd
import pytest

from data_processor import clean_data, get_common_faults, get_repair_barriers, get_repair_outcomes, get_summary_stats
from utils.normalize import normalize, map_status


@pytest.fixture
def raw():
    # Synthetic unit-test rows only; not ORA statistics.
    return pd.DataFrame({
        "id": ["a-1", "a-2", "a-3", "a-4", "a-5"],
        "data_provider": ["P"] * 5,
        "product_category": ["Laptop", "Laptop", "Phone", "Phone", "Laptop"],
        "brand": ["Acme", "Unknown", "Beta", "Beta", "Acme"],
        "country": ["gbr"] * 5,
        "repair_status": ["Fixed", "End of life", "Repairable", "Unknown", None],
        "repair_barrier_if_end_of_life": ["", "Spare parts not available", "", "", ""],
        "problem": ["No power", "Battery issue", "Screen fault", "No power", ""],
        "event_date": ["2024-01-01", "2024-02-01", "2025-01-01", "bad-date", "2025-02-01"],
    })


def test_ords_text_enums_and_outcome_denominator(raw):
    cleaned = clean_data(raw)
    stats = get_summary_stats(cleaned)
    assert stats["total_records"] == 5
    assert stats["successful_repairs"] == 1
    assert stats["unsuccessful_repairs"] == 1
    assert stats["repairable_not_completed"] == 1
    assert stats["unknown_outcomes"] == 1
    assert stats["missing_outcomes"] == 1
    assert stats["success_rate_pct"] == 50.0


def test_deduplication_uses_global_ords_id(raw):
    duplicate = pd.concat([raw, raw.iloc[[0]]], ignore_index=True)
    assert len(clean_data(duplicate)) == 5


def test_numeric_status_codes_are_not_assumed():
    result = clean_data(pd.DataFrame({"repair_status": ["1", "2", "3"]}))
    assert set(result["outcome_group"]) == {"Unrecognized status"}


def test_brand_unknown_is_missing_and_country_uppercase(raw):
    result = clean_data(raw)
    assert pd.isna(result.loc[1, "brand"])
    assert set(result["country"]) == {"GBR"}


def test_fault_and_barrier_helpers(raw):
    result = clean_data(raw)
    faults = get_common_faults(result)
    barriers = get_repair_barriers(result)
    assert faults.iloc[0]["problem"] == "no power"
    assert faults.iloc[0]["count"] == 2
    assert barriers.iloc[0]["barrier"] == "Spare parts not available"


def test_outcome_distribution_includes_all_rows(raw):
    assert get_repair_outcomes(clean_data(raw))["count"].sum() == 5


def test_dashboard_normalizer_keeps_repairable_separate(raw):
    result = normalize(raw)
    assert result["status"].tolist() == ["Repaired", "Failed", "Repairable", "Unknown", "Unknown"]
    assert map_status("not repairable") == "Failed"


def test_invalid_limit_raises(raw):
    with pytest.raises(ValueError):
        get_common_faults(clean_data(raw), limit=0)


def test_plain_and_gzip_dataset_loading(tmp_path):
    import gzip
    from data_processor import load_data

    raw = pd.DataFrame({
        "id": ["csv-1"],
        "data_provider": ["Test"],
        "product_category": ["Laptop"],
        "repair_status": ["Fixed"],
    })
    csv_path = tmp_path / "OpenRepairData_v0.3_aggregate_202607_eee.csv"
    raw.to_csv(csv_path, index=False)
    assert load_data(path=csv_path).iloc[0]["repair_status"] == "Fixed"

    gzip_path = tmp_path / "OpenRepairData_v0.3_aggregate_202607_eee.csv.gz"
    with gzip.open(gzip_path, "wt", encoding="utf-8") as stream:
        raw.to_csv(stream, index=False)
    csv_path.unlink()
    assert load_data(path=gzip_path).iloc[0]["repair_status"] == "Fixed"


def test_not_repairable_is_failed_not_repairable_status():
    assert map_status("not repairable") == "Failed"
    assert map_status("Repairable") == "Repairable"
