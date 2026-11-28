# Repairability Intelligence — Data Module

## Dataset source
Open Repair Alliance (ORA), Open Repair Data Standard (ORDS) v0.3. The October 2026 release covers records through 31 July 2026.

- EEE (electrical/electronic items): 416,282 records
- Non-EEE: 203,591 records
- Combined published total: 619,873 records
- Licence: Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)

Official downloads: https://openrepair.org/open-data/downloads/
Official repository: https://github.com/openrepair/data

EEE CSV:
https://github.com/openrepair/data/raw/refs/heads/main/OpenRepairData_v0.3_aggregate_202607_eee.csv

Optional non-EEE CSV:
https://github.com/openrepair/data/raw/refs/heads/main/OpenRepairData_v0.3_aggregate_202607_non-eee.csv

## Setup
1. Download the EEE CSV and place it in this directory as OpenRepairData_v0.3_aggregate_202607_eee.csv.
2. Install dependencies: pip install -r requirements.txt
3. Import the module from the repository root: from data_processor import load_data

The EEE CSV is the recommended input for an electronics repairability dashboard. Keep raw CSVs out of Git; they are large and are ignored by the repository .gitignore. Use Git LFS only if the team explicitly decides to version the data file.

For both datasets, place the non-EEE CSV beside the EEE CSV and call load_data(include_non_eee=True).

## Cleaning and analytics
The module standardizes whitespace, category and brand presentation; parses dates and numeric fields; maps ORDS repair status and barrier codes; preserves unrecognized values; and deduplicates by (data_provider, id), not ID alone. Problem text is lowercased and whitespace-normalized only; no semantic fault prediction or translation is attempted.

Available functions:
- load_data(): load and clean the EEE CSV; optionally combine non-EEE data.
- clean_data(df): clean an already-loaded pandas DataFrame.
- get_categories(df), get_category_data(df, category)
- get_summary_stats(df, category=None)
- get_common_faults(df, category=None, limit=10)
- get_repair_outcomes(df, category=None)
- get_repair_barriers(df, category=None, limit=None)
- get_category_stats(df), get_brand_stats(df, min_records=20)
- get_time_trends(df, frequency="Y")

Outcome interpretation:
- Fixed = successful repair.
- Repairable = repairable but not completed at the event; it is not counted as a failure.
- End of life = unsuccessful repair.
- Unknown and missing statuses remain separate.
- Success rate = Fixed / (Fixed + End of life). Repairable, Unknown and Missing are excluded from this denominator; outcome distribution uses all records.

## Limitations
ORA records come from community repair events and are not a representative sample of all repairs or devices sold. The results describe observed repair attempts, not population-wide product failure probabilities. Problem descriptions are free text, may be multilingual, and are counted as normalized exact phrases rather than inferred fault classes. Brand comparisons are descriptive and should use a minimum record threshold. Trend analysis depends on valid event dates. This dataset is a periodic release, not live or real-time.

Do not use synthetic test fixtures as dashboard data.

## Attribution
Open Repair Alliance, Open Repair Data (ORDS v0.3), October 2026 release.
https://openrepair.org/open-data/downloads/
Licensed CC BY-SA 4.0. Attribute ORA and retain the same licence for adapted dataset distributions.
