# Repairability Intelligence Engine

A Streamlit dashboard for exploring recorded repair data by product category: common problems, repair outcomes, repair barriers and time trends. Insights are rule-based and calculated from the selected records.

## Project modules
- `app.py` — interactive Streamlit dashboard (Member 1)
- `data_processor.py` — ORDS v0.3 cleaning and analytics (Member 2)
- `insights.py` — rule-based plain-language insights (Member 3)
- `ui_theme.py`, `styles.css` — shared visual theme
- `utils/normalize.py` — maps ORDS and uploaded CSV columns to dashboard fields
- `data/README.md` — official dataset instructions and metric definitions

## Setup (Windows PowerShell)
```powershell
git clone https://github.com/manthanco8/grout_bhar_denge.git
cd grout_bhar_denge
git checkout member2-data
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```
If activation is blocked, run `Set-ExecutionPolicy -Scope Process Bypass` in the current PowerShell window.

## Dataset
Download the ORA EEE CSV and save it in `data/` using the exact filename in [data/README.md](data/README.md). Raw CSVs are intentionally excluded from Git. Without the CSV, the app opens in clearly labelled mock-data Demo Mode.

## Run and test
```powershell
streamlit run app.py
python -m pytest -q
```

The sidebar supports the project dataset, an uploaded CSV, or synthetic mock data. Test fixtures and mock data are not real ORA statistics.

## Metric definitions
- ORDS `Fixed` = successful.
- ORDS `Repairable` = repairable but not completed at that event; kept separate.
- ORDS `End of life` = unsuccessful.
- `Unknown` and missing statuses are not counted as successes or failures.
- Success rate = `Fixed / (Fixed + End of life)`; Repairable, Unknown and missing are excluded.
- Fault and barrier percentages use only records where the relevant field is recorded.

ORA data consists of community repair-event records. It is not a representative sample of all devices, repairs or products sold. Brand/category comparisons are descriptive, not causal product-quality rankings.

## Attribution
Open Repair Alliance, Open Repair Data Standard v0.3, CC BY-SA 4.0: https://creativecommons.org/licenses/by-sa/4.0/.
