import { RotateCcw, Upload } from "lucide-react";

function MultiCheckboxGroup({ label, options, selected, onChange }) {
  if (!options.length) return null;

  const toggleItem = (item) => {
    if (selected.includes(item)) {
      onChange(selected.filter((x) => x !== item));
    } else {
      onChange([...selected, item]);
    }
  };

  return (
    <div className="filter-group">
      <div className="filter-group-head">
        <span className="sidebar-label">{label}</span>
        <div className="filter-group-actions">
          <button type="button" className="link-btn" onClick={() => onChange(options)}>
            All
          </button>
          <button type="button" className="link-btn" onClick={() => onChange([])}>
            Clear
          </button>
        </div>
      </div>
      <div className="checkbox-list">
        {options.map((opt) => (
          <label key={opt} className="checkbox-item">
            <input
              type="checkbox"
              checked={selected.includes(opt)}
              onChange={() => toggleItem(opt)}
            />
            <span>{opt}</span>
          </label>
        ))}
      </div>
    </div>
  );
}

export default function FilterSidebar({
  isOpen,
  dataSource,
  onSelectDataSource,
  onUploadCsv,
  uploadedFileName,
  totalCount,
  filteredCount,
  options,
  capabilities,
  filters,
  onUpdateFilters,
  onResetFilters,
}) {
  const pct = totalCount > 0 ? ((filteredCount / totalCount) * 100).toFixed(1) : "0.0";

  return (
    <aside className={`sidebar ${isOpen ? "open" : ""}`}>
      <div className="sidebar-brand">
        <h2 className="sidebar-title">Control Panel</h2>
      </div>

      <div className="sidebar-section">
        <span className="sidebar-label">Data Source</span>
        <div className="segmented">
          <button
            type="button"
            className={dataSource === "demo" ? "active" : ""}
            onClick={() => onSelectDataSource("demo")}
          >
            Demo Data
          </button>
          <button
            type="button"
            className={dataSource === "csv" ? "active" : ""}
            onClick={() => onSelectDataSource("csv")}
          >
            Upload CSV
          </button>
        </div>

        {dataSource === "csv" && (
          <label className="upload-box">
            <input
              type="file"
              accept=".csv,text/csv"
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) onUploadCsv(file);
              }}
            />
            <Upload size={16} style={{ marginBottom: 4 }} />
            <div>{uploadedFileName ? `Loaded: ${uploadedFileName}` : "Click to choose a repair CSV"}</div>
          </label>
        )}
      </div>

      <div className="counter-box">
        Showing <strong>{filteredCount.toLocaleString()}</strong> of{" "}
        <strong>{totalCount.toLocaleString()}</strong> records ({pct}%)
      </div>

      <button type="button" className="btn-secondary" onClick={onResetFilters}>
        <RotateCcw size={14} />
        Reset All Filters
      </button>

      {capabilities.category && (
        <MultiCheckboxGroup
          label="Device Category"
          options={options.categories}
          selected={filters.categories}
          onChange={(vals) => onUpdateFilters({ ...filters, categories: vals })}
        />
      )}

      {capabilities.status && (
        <MultiCheckboxGroup
          label="Repair Outcome"
          options={options.statuses}
          selected={filters.statuses}
          onChange={(vals) => onUpdateFilters({ ...filters, statuses: vals })}
        />
      )}

      {capabilities.barrier && (
        <MultiCheckboxGroup
          label="Repair Barrier"
          options={options.barriers}
          selected={filters.barriers}
          onChange={(vals) => onUpdateFilters({ ...filters, barriers: vals })}
        />
      )}

      {capabilities.year && options.years.length >= 2 && (
        <div className="filter-group">
          <div className="filter-group-head">
            <span className="sidebar-label">Year Range</span>
          </div>
          <div className="year-row">
            <select
              className="year-select"
              aria-label="Start year"
              value={filters.yearRange[0]}
              onChange={(e) => {
                const start = Number(e.target.value);
                onUpdateFilters({
                  ...filters,
                  yearRange: [start, Math.max(start, filters.yearRange[1])],
                });
              }}
            >
              {options.years.map((y) => (
                <option key={y} value={y}>
                  From {y}
                </option>
              ))}
            </select>
            <select
              className="year-select"
              aria-label="End year"
              value={filters.yearRange[1]}
              onChange={(e) => {
                const end = Number(e.target.value);
                onUpdateFilters({
                  ...filters,
                  yearRange: [Math.min(filters.yearRange[0], end), end],
                });
              }}
            >
              {options.years.map((y) => (
                <option key={y} value={y}>
                  To {y}
                </option>
              ))}
            </select>
          </div>
        </div>
      )}
    </aside>
  );
}
