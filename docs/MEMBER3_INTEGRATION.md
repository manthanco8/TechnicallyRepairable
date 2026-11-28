# Member integration contract

## Member 2 — data module
`data_processor.load_data()` returns a cleaned DataFrame retaining ORDS source columns and adding `repair_status_raw`, `repair_barrier`, `problem_normalized` and `outcome_group`.

ORDS text enums:
- `Fixed` → successful
- `Repairable` → repairable, not completed
- `End of life` → unsuccessful
- `Unknown` / missing → unknown or missing

The schema uses `id` as its primary key. Do not assume numeric status or barrier codes.

## Member 1 — dashboard normalization
`utils.normalize.normalize(df)` maps:
- `product_category` → `category`
- `repair_status` → `status`
- `repair_barrier_if_end_of_life` → `barrier`
- `event_date` → `date`

Dashboard statuses are `Repaired`, `Repairable`, `Failed`, `Partial` (for compatible non-ORDS uploads) and `Unknown`. The success denominator is only Repaired + Failed.

## Member 3 — insights
```python
from insights import generate_insights
from ui_theme import render_insights

result = generate_insights(
    {"total_records": len(df), "outcomes": df["status"].value_counts().to_dict()},
    df["problem"].dropna().value_counts(),
    df["barrier"].dropna().value_counts(),
    selected_category,
)
render_insights(result, st=st)
```

The insights function returns a structured dictionary with a headline, sections, limitations and warnings. It is rule-based and does not call an LLM or paid API. Repairable is not counted as success or failure.

## Tests
```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```
All test fixtures are synthetic and must not be used as real dashboard statistics.
