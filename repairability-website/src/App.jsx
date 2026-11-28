import { useMemo, useState } from "react";
import Papa from "papaparse";
import { AlertTriangle, Search, SlidersHorizontal, Wrench, X } from "lucide-react";
import ChartsGrid from "./components/ChartsGrid";
import DataExplorer from "./components/DataExplorer";
import FilterSidebar from "./components/FilterSidebar";
import { getMockRepairData } from "./utils/mockData";
import {
  countBy,
  generateInsights,
  isBenignBarrier,
  normalizeRepairData,
} from "./utils/dataUtils";

function buildFilterDefaults(rows, capabilities) {
  const categories = capabilities.category
    ? Array.from(new Set(rows.map((r) => r.device_category))).sort()
    : [];
  const brands = capabilities.brand
    ? Array.from(new Set(rows.map((r) => r.brand))).filter(Boolean).sort()
    : [];
  const statuses = capabilities.status
    ? Array.from(new Set(rows.map((r) => r.repair_status))).sort()
    : [];
  const barriers = capabilities.barrier
    ? Array.from(new Set(rows.map((r) => r.repair_barrier))).sort()
    : [];
  const years = capabilities.year
    ? Array.from(new Set(rows.map((r) => r.year).filter((y) => y !== null))).sort((a, b) => a - b)
    : [];

  return {
    options: { categories, brands, statuses, barriers, years },
    defaults: {
      categories,
      brands,
      statuses,
      barriers,
      yearRange: years.length >= 2 ? [years[0], years[years.length - 1]] : [0, 9999],
    },
  };
}

export default function App() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [dataSource, setDataSource] = useState("demo");
  const [uploadedFileName, setUploadedFileName] = useState("");
  const [uploadedRows, setUploadedRows] = useState(null);
  const [uploadError, setUploadError] = useState("");
  const [searchQuery, setSearchQuery] = useState("");

  const mockRows = useMemo(() => getMockRepairData(360, 42), []);

  const activeRawRows = useMemo(() => {
    if (dataSource === "csv" && uploadedRows) return uploadedRows;
    return mockRows;
  }, [dataSource, uploadedRows, mockRows]);

  const normalized = useMemo(() => normalizeRepairData(activeRawRows), [activeRawRows]);
  const { options, defaults } = useMemo(
    () => buildFilterDefaults(normalized.rows, normalized.capabilities),
    [normalized]
  );

  const [filters, setFilters] = useState(defaults);

  const applyDatasetReset = (nextRows) => {
    const nextNorm = normalizeRepairData(nextRows);
    const { defaults: nextDefaults } = buildFilterDefaults(nextNorm.rows, nextNorm.capabilities);
    setFilters(nextDefaults);
    setSearchQuery("");
  };

  const handleSelectDataSource = (source) => {
    setDataSource(source);
    setUploadError("");
    if (source === "demo") {
      applyDatasetReset(mockRows);
    } else if (source === "csv" && uploadedRows) {
      applyDatasetReset(uploadedRows);
    }
  };

  const handleUploadCsv = (file) => {
    setUploadError("");
    Papa.parse(file, {
      header: true,
      skipEmptyLines: true,
      complete: (results) => {
        if (!results.data || !results.data.length) {
          setUploadError("Uploaded CSV contains no data rows.");
          return;
        }
        setUploadedRows(results.data);
        setUploadedFileName(file.name);
        setDataSource("csv");
        applyDatasetReset(results.data);
      },
      error: (err) => {
        setUploadError(`Failed to parse CSV: ${err.message}`);
      },
    });
  };

  const filteredRows = useMemo(() => {
    const { capabilities } = normalized;
    const q = searchQuery.trim().toLowerCase();

    return normalized.rows.filter((row) => {
      // 1. Sidebar filters
      if (capabilities.category && !filters.categories.includes(row.device_category)) return false;
      if (capabilities.brand && filters.brands && !filters.brands.includes(row.brand)) return false;
      if (capabilities.status && !filters.statuses.includes(row.repair_status)) return false;
      if (capabilities.barrier && !filters.barriers.includes(row.repair_barrier)) return false;
      if (capabilities.year && options.years.length >= 2 && row.year !== null) {
        if (row.year < filters.yearRange[0] || row.year > filters.yearRange[1]) return false;
      }

      // 2. Global search bar across brand, category, problem/fault, status, barrier, id
      if (q) {
        const match =
          (row.brand && row.brand.toLowerCase().includes(q)) ||
          (row.device_category && row.device_category.toLowerCase().includes(q)) ||
          (row.problem && row.problem.toLowerCase().includes(q)) ||
          (row.repair_barrier && row.repair_barrier.toLowerCase().includes(q)) ||
          (row.repair_status && row.repair_status.toLowerCase().includes(q)) ||
          (row.repair_id && row.repair_id.toLowerCase().includes(q));
        if (!match) return false;
      }

      return true;
    });
  }, [normalized, filters, options.years, searchQuery]);

  const insights = useMemo(
    () => generateInsights(filteredRows, normalized.capabilities),
    [filteredRows, normalized.capabilities]
  );

  const isDemoMode = dataSource === "demo" || !uploadedRows;
  const totalAll = normalized.rows.length;
  const totalFiltered = filteredRows.length;

  const succeededCount = filteredRows.filter((r) => r.repair_status === "Succeeded").length;
  const successRateStr =
    totalFiltered > 0 && normalized.capabilities.status
      ? `${((succeededCount / totalFiltered) * 100).toFixed(1)}%`
      : normalized.capabilities.status
        ? "0.0%"
        : "N/A";
  const successSub = normalized.capabilities.status
    ? `${succeededCount.toLocaleString()} of ${totalFiltered.toLocaleString()} fixed`
    : "Status column unavailable";

  const topFaultEntry =
    totalFiltered > 0 && normalized.capabilities.problem
      ? countBy(filteredRows, (r) => r.problem)[0]
      : null;

  const realBarrierRows = filteredRows.filter((r) => !isBenignBarrier(r.repair_barrier));
  const topBarrierEntry =
    realBarrierRows.length > 0 && normalized.capabilities.barrier
      ? countBy(realBarrierRows, (r) => r.repair_barrier)[0]
      : null;

  const scopedOptions = useMemo(() => {
    if (!normalized.capabilities.brand || !normalized.capabilities.category || !filters.categories.length) {
      return options;
    }
    const scopedBrands = Array.from(
      new Set(
        normalized.rows
          .filter((r) => filters.categories.includes(r.device_category))
          .map((r) => r.brand)
      )
    )
      .filter(Boolean)
      .sort();
    return { ...options, brands: scopedBrands };
  }, [normalized, options, filters.categories]);

  const handleUpdateFilters = (nextFilters) => {
    if (nextFilters.categories !== filters.categories && normalized.capabilities.brand) {
      const nextBrands = Array.from(
        new Set(
          normalized.rows
            .filter((r) => nextFilters.categories.includes(r.device_category))
            .map((r) => r.brand)
        )
      )
        .filter(Boolean)
        .sort();
      const preserved = nextFilters.brands.filter((b) => nextBrands.includes(b));
      nextFilters = { ...nextFilters, brands: preserved.length ? preserved : nextBrands };
    }
    setFilters(nextFilters);
  };

  return (
    <div className="app-shell">
      <FilterSidebar
        isOpen={sidebarOpen}
        dataSource={dataSource}
        onSelectDataSource={handleSelectDataSource}
        onUploadCsv={handleUploadCsv}
        uploadedFileName={uploadedFileName}
        totalCount={totalAll}
        filteredCount={totalFiltered}
        options={scopedOptions}
        capabilities={normalized.capabilities}
        filters={filters}
        onUpdateFilters={handleUpdateFilters}
        onResetFilters={() => {
          setFilters(defaults);
          setSearchQuery("");
        }}
      />

      <main className="main-content">
        <div className="mobile-bar">
          <button
            type="button"
            className="btn-secondary"
            onClick={() => setSidebarOpen((prev) => !prev)}
          >
            <SlidersHorizontal size={15} />
            {sidebarOpen ? "Hide Filters" : "Show Filters & Data Source"}
          </button>
        </div>

        <header className="hero-header">
          <div className="hero-title-wrap">
            <div className="hero-icon">
              <Wrench size={22} />
            </div>
            <div>
              <h1 className="hero-title">Repairability Intelligence</h1>
              <p className="hero-subtitle">
                Interactive diagnostics for electronics failure modes, repair outcomes, and systemic barriers
              </p>
            </div>
          </div>
          <span className={`status-pill ${isDemoMode ? "demo" : "csv"}`}>
            {isDemoMode ? "● Demo Mode · Mock Data" : `● Uploaded CSV · ${uploadedFileName}`}
          </span>
        </header>

        {/* Global Search Bar */}
        <div className="hero-search-container">
          <div className="hero-search-wrapper">
            <Search className="hero-search-icon" size={19} />
            <input
              type="text"
              className="hero-search-input"
              placeholder="Search by brand (Apple, Samsung, Dell...), category (Mobile, Laptop, Audio...), fault or barrier..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
            {searchQuery && (
              <button
                type="button"
                className="hero-search-clear"
                onClick={() => setSearchQuery("")}
                title="Clear search"
              >
                <X size={16} />
              </button>
            )}
          </div>
          {searchQuery && (
            <div className="hero-search-indicator">
              Filtering for <strong>&ldquo;{searchQuery}&rdquo;</strong> &bull; {totalFiltered} of {totalAll} records match
            </div>
          )}
        </div>

        {isDemoMode && (
          <div className="banner">
            <div className="banner-left">
              <AlertTriangle size={17} />
              <span>
                <strong>Demo Mode:</strong> Showing built-in mock repair data. Switch to{" "}
                <strong>Upload CSV</strong> in the sidebar to analyze your own repair dataset.
              </span>
            </div>
          </div>
        )}

        {uploadError && (
          <div className="banner" style={{ borderColor: "rgba(239, 68, 68, 0.45)", color: "#fca5a5" }}>
            <span>{uploadError}</span>
          </div>
        )}

        <section className="kpi-grid">
          <div className="kpi-card">
            <div>
              <div className="kpi-label">Total Recorded Repairs</div>
              <div className="kpi-value">{totalFiltered.toLocaleString()}</div>
            </div>
            <div className="kpi-sub">Of {totalAll.toLocaleString()} total records</div>
          </div>

          <div className="kpi-card">
            <div>
              <div className="kpi-label">Repair Success Rate</div>
              <div className="kpi-value">{successRateStr}</div>
            </div>
            <div className="kpi-sub">{successSub}</div>
          </div>

          <div className="kpi-card">
            <div>
              <div className="kpi-label">Top Reported Fault</div>
              <div className={`kpi-value ${topFaultEntry && topFaultEntry[0].length > 16 ? "compact" : ""}`}>
                {topFaultEntry ? topFaultEntry[0] : "N/A"}
              </div>
            </div>
            <div className="kpi-sub">
              {topFaultEntry
                ? `${topFaultEntry[1].toLocaleString()} cases (${((topFaultEntry[1] / (totalFiltered || 1)) * 100).toFixed(1)}%)`
                : "No matching records"}
            </div>
          </div>

          <div className="kpi-card">
            <div>
              <div className="kpi-label">#1 Repair Barrier</div>
              <div className={`kpi-value ${topBarrierEntry && topBarrierEntry[0].length > 16 ? "compact" : ""}`}>
                {topBarrierEntry ? topBarrierEntry[0] : normalized.capabilities.barrier ? "None Reported" : "N/A"}
              </div>
            </div>
            <div className="kpi-sub">
              {topBarrierEntry
                ? `${topBarrierEntry[1].toLocaleString()} obstacle reports`
                : "No repair obstacles logged"}
            </div>
          </div>
        </section>

        {totalFiltered === 0 ? (
          <div className="empty-state" style={{ marginBottom: "1.4rem" }}>
            No repair records match your active search or filters. Click &ldquo;Reset All Filters&rdquo; in the sidebar or clear the search bar.
          </div>
        ) : (
          <>
            <ChartsGrid rows={filteredRows} capabilities={normalized.capabilities} />

            <section className="insights-section">
              <h2 className="section-title">Key Insights & Recommendations</h2>
              <div className="insights-grid">
                {insights.map((ins) => (
                  <article key={ins.title} className={`insight-card tone-${ins.tone || "info"}`}>
                    <div className="insight-title">{ins.title}</div>
                    <div className="insight-detail">{ins.detail}</div>
                  </article>
                ))}
              </div>
            </section>

            <DataExplorer rows={filteredRows} columns={normalized.columns} />
          </>
        )}
      </main>
    </div>
  );
}
