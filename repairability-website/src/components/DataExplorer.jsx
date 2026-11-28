import { useMemo, useState } from "react";
import { ChevronDown, ChevronUp, Download } from "lucide-react";
import { rowsToCsv } from "../utils/dataUtils";

const PAGE_SIZE = 15;

export default function DataExplorer({ rows, columns }) {
  const [expanded, setExpanded] = useState(false);
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(1);

  const searchedRows = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return rows;
    return rows.filter((row) =>
      columns.some((col) => String(row[col] ?? "").toLowerCase().includes(q))
    );
  }, [rows, columns, query]);

  const totalPages = Math.max(1, Math.ceil(searchedRows.length / PAGE_SIZE));
  const safePage = Math.min(page, totalPages);
  const visibleRows = searchedRows.slice((safePage - 1) * PAGE_SIZE, safePage * PAGE_SIZE);

  const handleDownload = () => {
    const csv = rowsToCsv(searchedRows, columns);
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "repairability_filtered.csv";
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  return (
    <section className="panel-card">
      <div
        className="explorer-header"
        role="button"
        tabIndex={0}
        onClick={() => setExpanded((prev) => !prev)}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            setExpanded((prev) => !prev);
          }
        }}
      >
        <div>
          <h3 className="panel-title">Data Explorer & CSV Export</h3>
          <span className="panel-note">
            {searchedRows.length.toLocaleString()} matching records ready to inspect or export
          </span>
        </div>
        {expanded ? <ChevronUp size={18} /> : <ChevronDown size={18} />}
      </div>

      {expanded && (
        <div>
          <div className="explorer-controls">
            <input
              type="text"
              className="search-input"
              placeholder="Search device, fault, brand, barrier..."
              value={query}
              onChange={(e) => {
                setQuery(e.target.value);
                setPage(1);
              }}
            />
            <button type="button" className="btn-primary" onClick={handleDownload}>
              <Download size={15} />
              Download Filtered CSV
            </button>
          </div>

          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  {columns.map((col) => (
                    <th key={col}>{col.replace(/_/g, " ")}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {visibleRows.map((row) => (
                  <tr key={row._rowIndex}>
                    {columns.map((col) => (
                      <td key={col}>
                        {col === "repair_status" ? (
                          <span className={`outcome-tag ${row[col]}`}>{row[col]}</span>
                        ) : (
                          String(row[col] ?? "")
                        )}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="pagination">
            <span>
              Page {safePage} of {totalPages}
            </span>
            <div className="pagination-btns">
              <button
                type="button"
                disabled={safePage <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
              >
                Previous
              </button>
              <button
                type="button"
                disabled={safePage >= totalPages}
                onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              >
                Next
              </button>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
