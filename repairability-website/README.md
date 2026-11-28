# Repairability Intelligence (React + Vite Web App)

Interactive analytics website for exploring electronics repair patterns, failure modes, repair outcomes, and systemic repair barriers.

## Features

- **Demo Mode & CSV Upload:** Starts with a deterministic 360-record electronics repair dataset and supports client-side CSV uploads via PapaParse.
- **Flexible Column Mapping:** Automatically normalizes common CSV column names (`category`/`product_category`, `problem`/`fault`/`issue`, `status`/`outcome`, `barrier`/`repair_barrier`, `date`/`year`).
- **Interactive Filtering:** Filter by Device Category, Repair Outcome, Repair Barrier, and Year Range with live record counts and one-click reset.
- **Dark Analytics Dashboard:** 4 KPI cards, 4 interactive Recharts visualizations (Top Faults, Outcomes Donut, Repair Barriers, Trends Over Time), automated Key Insights & Recommendations, and a searchable Data Explorer with CSV export.

## Windows PowerShell Setup & Run

> Requires **Node.js 18+** (`winget install OpenJS.NodeJS.LTS` if not installed).

```powershell
npm install
npm run dev
```

For a production build:

```powershell
npm run build
npm run preview
```
