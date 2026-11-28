# Open Repair Data (ORDS v0.3)

## Official source
- Open Repair Alliance downloads: https://openrepair.org/open-data/downloads/
- Official repository: https://github.com/openrepair/data
- Published schema: https://github.com/openrepair/data/blob/main/tableschema.json
- Licence: CC BY-SA 4.0

The October 2026 release contains data through 31 July 2026. The ORA repository reports 416,282 EEE records and 203,591 non-EEE records (619,873 combined). These are published release counts, not counts independently calculated by this application.

## Download
Download the EEE aggregate CSV and save it in this folder as:
`OpenRepairData_v0.3_aggregate_202607_eee.csv` (plain CSV; `.csv.gz` is also supported)

Optional: save the non-EEE aggregate CSV beside it as:
`OpenRepairData_v0.3_aggregate_202607_non-eee.csv`

Raw CSVs are intentionally excluded from Git because they are large. Do not commit them unless the team explicitly agrees on a large-file storage method.

## Load
```python
from data_processor import load_data, get_summary_stats
repairs = load_data()
print(get_summary_stats(repairs))
all_repairs = load_data(include_non_eee=True)
```
A custom EEE CSV path can be passed to `load_data(path="path/to/file.csv")`.

## Schema and cleaning
The processor follows the published ORDS v0.3 aggregate schema. Important fields include `id`, `data_provider`, `country`, `product_category`, `brand`, `product_age`, `repair_status`, `repair_barrier_if_end_of_life`, `group_identifier`, `event_date` and `problem`.

- `id` is the schema primary key and is used for deduplication.
- Repair statuses are text enums: `Fixed`, `Repairable`, `End of life`, `Unknown`. Numeric status-code mappings are not assumed.
- Barrier values are text enums such as `Spare parts not available`, `No way to open product` and `Product too worn out`.
- The schema treats brand value `Unknown` as missing.
- Dates and numeric fields are parsed safely; invalid values become missing.
- Unrecognized enum values are preserved and flagged.
- Problem descriptions are whitespace-normalized and case-folded for exact phrase counts only; no semantic fault classification or translation is attempted.

## Metrics
- Fixed = successful repair.
- End of life = unsuccessful repair attempt.
- Repairable = repairable item not completed at that event; it is not counted as failure.
- Unknown and missing statuses are not silently counted as successes or failures.
- Success rate = `Fixed / (Fixed + End of life)`. Repairable, Unknown and missing outcomes are excluded.
- Outcome distribution percentages use all records in the selected subset.
- Fault percentages use records with a non-empty problem description.
- Barrier percentages use records with a recorded barrier.

The dataset consists of recorded community repair events. It is not a representative sample of all products or repair attempts. Brand comparisons are descriptive and may reflect differences in the types of devices and repair events recorded. Trends depend on valid event dates.

## Attribution
Attribute Open Repair Alliance, Open Repair Data Standard v0.3. Adapted dataset distributions must retain CC BY-SA 4.0: https://creativecommons.org/licenses/by-sa/4.0/.
