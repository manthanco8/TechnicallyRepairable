# Repairability Intelligence

A student project for exploring electronics repair records, common faults, repair outcomes and barriers to repair.

## Choose the application

This repository currently contains two front ends:

- **Streamlit dashboard (recommended for the integrated Python project):** `grout_bhar_denge/app.py`
- **React/Vite website prototype:** `repairability-website/` (runs separately and currently uses demo data or a user-uploaded CSV)

The Python dashboard includes a built-in demo dataset, so it can start even before the official Open Repair Alliance dataset is downloaded.

## Run the Streamlit dashboard on Windows

### Requirements
- Python 3.10 or newer
- Internet connection for the first dependency installation

### Easiest method
1. Download the repository using GitHub's **Code → Download ZIP** option and extract it.
2. Open the extracted `grout_bhar_denge` folder in File Explorer.
3. Double-click `run_streamlit_app.bat`.
4. On first run, the launcher creates a local virtual environment, installs dependencies and starts the dashboard.
5. Open the local URL printed in the terminal (usually `http://localhost:8501`).

### Manual method
Open PowerShell in the repository root and run:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run grout_bhar_denge/app.py
```

If the `py` launcher is unavailable, use `python` instead.

## Data modes

- **Mock Data (Demo):** built-in synthetic sample data. It is for demonstrating the interface only and must not be presented as real-world findings.
- **Project Dataset:** loads the official ORDS v0.3 EEE aggregate dataset if it is placed in `data/` using the filename documented in [data/README.md](data/README.md).
- **Upload CSV:** lets you inspect a compatible repair-record CSV.

The large raw ORA dataset is intentionally not stored in this repository. Without it, the dashboard uses clearly labelled demo data.

## Data methodology

For ORA records, the success rate is calculated as:

`Fixed / (Fixed + End of life) × 100`

Repairable, Unknown and missing outcomes are excluded from the denominator. These are community repair-event records, not a representative sample of all devices or repair attempts. See [data/README.md](data/README.md) for source, licence, data limitations and field notes.

## Run the React website separately

Requires Node.js 18 or newer.

```powershell
cd repairability-website
npm install
npm run dev
```

The React site is a separate front-end prototype; it does not automatically use the Python processor or the ORA dataset.

## Repository map

```text
.
├── .github/workflows/       # Python test workflow
├── .streamlit/config.toml   # Streamlit theme
├── data/                    # Dataset instructions and category reference
├── grout_bhar_denge/
│   ├── app.py               # Main Streamlit dashboard
│   └── utils/mock_data.py   # Clearly labelled demo data generator
├── repairability-website/   # Separate React/Vite prototype
├── tests/                   # Data processor tests
├── utils/                   # Data normalization helpers
├── data_processor.py        # ORDS v0.3 loading and analytics
├── requirements.txt         # Python runtime dependencies
└── run_streamlit_app.bat    # Windows one-click launcher
```

## Current limitations

- The official raw dataset must be downloaded separately.
- The Member 3 `insights.py`, presentation deck and demo documentation are not yet integrated into the main branch.
- The React prototype and Streamlit dashboard are separate applications; they do not share a backend yet.
- Run the tests with `python -m pytest` after installing `requirements-dev.txt`.
