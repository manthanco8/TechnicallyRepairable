# Repairability Intelligence

An interactive project for exploring electronics repair records, common faults, repair outcomes and repair barriers.

This repository currently contains two separate interfaces:

- **Streamlit dashboard (Python):** the main analytics dashboard, with demo mode, CSV upload and ORA dataset support.
- **React website (Vite):** a separate frontend prototype in `repairability-website/`.

The two interfaces are independent. Start the Streamlit dashboard using the steps below.

## 1. Requirements

- Windows 10/11
- Python 3.10 or newer
- Internet connection for the first dependency installation

## 2. Quick start — Streamlit dashboard

### Option A: easiest way

Double-click `run_streamlit_app.bat` in the repository folder. The script creates a local virtual environment, installs Python dependencies on first run, and starts Streamlit.

### Option B: manual setup

Open PowerShell in the repository folder and run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

If PowerShell blocks virtual-environment activation, run this once in the same PowerShell window:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
```

Then activate the environment again.

## 3. Data modes

- **Demo mode:** works immediately after installation using generated sample records. These are synthetic examples, not real repair statistics.
- **Open Repair Alliance data:** download the EEE aggregate dataset from [Open Repair Alliance downloads](https://openrepair.org/open-data/downloads/) and place it in `data/` using this filename:
  `OpenRepairData_v0.3_aggregate_202607_eee.csv`
- **CSV upload:** use the dashboard uploader to inspect a compatible repair-record CSV.

Raw ORA data files are intentionally excluded from Git because they can be large. The dashboard will use Demo Mode until the dataset is placed in the expected location.

### Data interpretation

The ORA dataset represents recorded community repair events, not every repair attempt or every product in use. The success-rate denominator is **Fixed + End of life**. Repairable, Unknown and missing outcomes are excluded. Do not interpret demo-mode values as real-world findings.

See [data/README.md](data/README.md) for dataset source, naming and methodology notes.

## 4. React website

The React/Vite prototype is separate from the Python dashboard.

```powershell
cd repairability-website
npm install
npm run dev
```

Requires Node.js 18 or newer. To create a production build:

```powershell
npm run build
```

## 5. Tests

Install development dependencies and run the Python tests:

```powershell
pip install -r requirements-dev.txt
pytest -q
```

## 6. Project layout

```text
.
├── .github/workflows/       # GitHub Actions
├── .streamlit/config.toml   # Streamlit theme
├── app.py                  # Streamlit dashboard entry point
├── data/                   # Dataset instructions and optional raw data
├── data_processor.py       # ORA data cleaning and analytics
├── insights.py             # Rule-based insights (Member 3)
├── ui_theme.py, styles.css  # Shared theme and insight cards
├── requirements.txt
├── requirements-dev.txt
├── run_streamlit_app.bat
├── tests/
├── utils/
│   ├── mock_data.py
│   └── normalize.py
└── repairability-website/  # Separate React/Vite app
```

## Attribution

Open Repair Alliance Open Repair Data Standard v0.3. Follow the dataset's [CC BY-SA 4.0 licence](https://creativecommons.org/licenses/by-sa/4.0/) when redistributing adapted dataset material.
