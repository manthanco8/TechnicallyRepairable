import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
from data_processor import clean_data, get_summary_stats, get_repair_outcomes

def test_outcome_denominator_and_unknowns():
    # Synthetic fixture is for unit testing only, not real repair statistics.
    raw = pd.DataFrame({
        "id": ["1", "2", "3", "4", "5"],
        "data_provider": ["P"] * 5,
        "product_category": ["Laptop"] * 5,
        "repair_status": ["1", "3", "2", "0", None],
        "problem": ["Won't start", "No power", "Won't start", "", None],
    })
    df = clean_data(raw)
    stats = get_summary_stats(df)
    assert stats["total_records"] == 5
    assert stats["successful_repairs"] == 1
    assert stats["unsuccessful_repairs"] == 1
    assert stats["repairable_not_completed"] == 1
    assert stats["unknown_outcomes"] == 1
    assert stats["missing_outcomes"] == 1
    assert stats["success_rate_pct"] == 50.0
    assert get_repair_outcomes(df)["count"].sum() == 5
