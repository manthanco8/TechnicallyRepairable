# TechnicallyRepairable


**Repairability Intelligence** — An interactive analytics dashboard for exploring electronics repair patterns, failure modes, repair outcomes, and systemic repair barriers.

---

## Project Structure

- `app.py` — Main Streamlit dashboard application (Member 1)
- `.streamlit/config.toml` — Modern dark UI theme configuration (Member 1)
- `utils/mock_data.py` — Deterministic mock repair data generator for Demo Mode (Member 1)
- `requirements.txt` — Python package dependencies (Member 1)
- `data_processor.py` & `data/` — Dataset loading and cleaning pipeline (Member 2)
- `insights.py` — Automated insights & recommendations engine (Member 3)

---

## Windows PowerShell Setup & Run

From the repository root:

```powershell
# 1. Create and activate a virtual environment (Python 3.10+)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the application
streamlit run app.py
```

If PowerShell blocks script activation, run once for the current session:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
```

---

## Data & Integration Modes

1. **Project Dataset (Default):** Automatically calls `data_processor.py` (or reads CSV files in `data/`) when available.
2. **Demo Mode Fallback:** If `data_processor.py` or a dataset CSV is not yet connected, the app runs seamlessly with generated mock repair data and displays a Demo Mode banner.
3. **Upload CSV:** Use the sidebar file uploader to inspect any repair CSV immediately. Column variations (e.g., `category`/`product_category`, `problem`/`fault`/`issue`, `status`/`outcome`, `barrier`/`repair_barrier`, `date`/`year`) are normalized automatically.
