// Flexible CSV column normalization, insights generation, and CSV export helpers.

const COLUMN_ALIASES = {
  device_category: [
    "device_category",
    "category",
    "product_category",
    "device_type",
    "device",
    "product",
    "appliance",
    "item_category",
    "product_group",
  ],
  brand: [
    "brand",
    "manufacturer",
    "make",
    "oem",
    "company",
    "brand_name",
  ],
  problem: [
    "problem",
    "fault",
    "issue",
    "defect",
    "symptom",
    "failure_mode",
    "problem_type",
    "fault_type",
    "repair_issue",
  ],
  repair_status: [
    "repair_status",
    "status",
    "outcome",
    "result",
    "repair_outcome",
    "fixed",
    "repaired",
    "success",
  ],
  repair_barrier: [
    "repair_barrier",
    "barrier",
    "barriers",
    "obstacle",
    "repair_obstacle",
    "reason_not_fixed",
    "failure_reason",
    "blocking_factor",
  ],
  repair_date: [
    "repair_date",
    "date",
    "event_date",
    "created_at",
    "logged_date",
    "timestamp",
    "repair_timestamp",
    "month",
  ],
  year: ["year", "repair_year", "event_year", "yr"],
};

const SUCCEEDED_VALUES = new Set([
  "succeeded",
  "success",
  "fixed",
  "repaired",
  "yes",
  "true",
  "1",
  "working",
  "complete",
  "completed",
  "resolved",
  "pass",
  "passed",
]);

const PARTIAL_VALUES = new Set([
  "partial",
  "partially fixed",
  "repairable",
  "pending",
  "in progress",
  "wip",
  "temporary",
  "workaround",
  "possible",
]);

const FAILED_VALUES = new Set([
  "failed",
  "fail",
  "end of life",
  "eol",
  "unrepairable",
  "no",
  "false",
  "0",
  "not fixed",
  "beyond repair",
  "scrapped",
  "broken",
  "unsuccessful",
]);

const BENIGN_BARRIERS = new Set([
  "",
  "none",
  "none reported",
  "no barrier",
  "no barrier reported",
  "no barrier / smooth repair",
  "smooth repair",
  "no obstacle",
  "n/a",
  "na",
  "not applicable",
  "unknown",
  "nan",
]);

export const OUTCOME_COLORS = {
  Succeeded: "#10B981",
  Partial: "#F59E0B",
  Failed: "#EF4444",
  Unknown: "#64748B",
};

function normalizeKey(col) {
  return String(col || "")
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "_")
    .replace(/^_+|_+$/g, "");
}

export function normalizeStatusValue(val) {
  if (val === null || val === undefined) return "Unknown";
  if (typeof val === "boolean") return val ? "Succeeded" : "Failed";

  const cleaned = String(val).trim().toLowerCase();
  if (!cleaned || cleaned === "nan" || cleaned === "none" || cleaned === "null" || cleaned === "n/a") {
    return "Unknown";
  }
  if (SUCCEEDED_VALUES.has(cleaned)) return "Succeeded";
  if (PARTIAL_VALUES.has(cleaned)) return "Partial";
  if (FAILED_VALUES.has(cleaned)) return "Failed";

  if (["unrepair", "not fix", "end of life", "beyond repair", "fail", "scrap"].some((t) => cleaned.includes(t))) {
    return "Failed";
  }
  if (["partial", "repairable", "pending", "work in progress"].some((t) => cleaned.includes(t))) {
    return "Partial";
  }
  if (["fix", "repair", "succeed", "success", "resolv"].some((t) => cleaned.includes(t))) {
    return "Succeeded";
  }
  return String(val).trim();
}

export function isBenignBarrier(val) {
  if (val === null || val === undefined) return true;
  return BENIGN_BARRIERS.has(String(val).trim().toLowerCase());
}

function parseDateSafe(val) {
  if (val === null || val === undefined) return null;
  const raw = String(val).trim();
  if (!raw) return null;
  const ts = Date.parse(raw);
  if (Number.isNaN(ts)) return null;
  const d = new Date(ts);
  if (d.getUTCFullYear() < 1990 || d.getUTCFullYear() > 2100) return null;
  return d.toISOString().slice(0, 10);
}

export function normalizeRepairData(rawRows) {
  if (!Array.isArray(rawRows) || rawRows.length === 0) {
    return {
      rows: [],
      columns: [],
      capabilities: {
        category: false,
        brand: false,
        problem: false,
        status: false,
        barrier: false,
        date: false,
        year: false,
      },
    };
  }

  const rawCols = Object.keys(rawRows[0]);
  const keyToOriginal = {};
  for (const col of rawCols) {
    const k = normalizeKey(col);
    if (!(k in keyToOriginal)) keyToOriginal[k] = col;
  }

  const resolvedSource = {};
  for (const [canonical, aliases] of Object.entries(COLUMN_ALIASES)) {
    for (const alias of aliases) {
      if (alias in keyToOriginal) {
        resolvedSource[canonical] = keyToOriginal[alias];
        break;
      }
    }
  }

  let hasValidDate = false;
  let hasValidYear = false;

  const rows = rawRows.map((row, idx) => {
    const out = { ...row, _rowIndex: idx };

    const catVal = resolvedSource.device_category ? row[resolvedSource.device_category] : null;
    out.device_category = catVal && String(catVal).trim() ? String(catVal).trim() : "Uncategorized";

    const brandVal = resolvedSource.brand ? row[resolvedSource.brand] : (row.brand || null);
    out.brand = brandVal && String(brandVal).trim() ? String(brandVal).trim() : "Generic / Other";

    const probVal = resolvedSource.problem ? row[resolvedSource.problem] : null;
    out.problem = probVal && String(probVal).trim() ? String(probVal).trim() : "Unspecified Fault";

    const statVal = resolvedSource.repair_status ? row[resolvedSource.repair_status] : null;
    out.repair_status = resolvedSource.repair_status ? normalizeStatusValue(statVal) : "Unknown";

    const barVal = resolvedSource.repair_barrier ? row[resolvedSource.repair_barrier] : null;
    out.repair_barrier = barVal && String(barVal).trim() ? String(barVal).trim() : "No Barrier Reported";

    const parsedDate = resolvedSource.repair_date ? parseDateSafe(row[resolvedSource.repair_date]) : null;
    if (parsedDate) {
      hasValidDate = true;
      out.repair_date = parsedDate;
    } else if (resolvedSource.repair_date) {
      out.repair_date = "";
    }

    let parsedYear = null;
    if (resolvedSource.year) {
      const yNum = Number(row[resolvedSource.year]);
      if (Number.isInteger(yNum) && yNum >= 1990 && yNum <= 2100) parsedYear = yNum;
    } else if (parsedDate) {
      parsedYear = Number(parsedDate.slice(0, 4));
    }

    if (parsedYear !== null) {
      hasValidYear = true;
      out.year = parsedYear;
    } else {
      out.year = null;
    }

    return out;
  });

  const displayCols = Array.from(
    new Set([
      ...(rawCols.includes("repair_id") ? ["repair_id"] : []),
      ...(hasValidDate ? ["repair_date"] : []),
      ...(hasValidYear ? ["year"] : []),
      "device_category",
      "brand",
      "problem",
      "repair_status",
      "repair_barrier",
      ...(rawCols.includes("estimated_cost_usd") ? ["estimated_cost_usd"] : []),
    ])
  );

  return {
    rows,
    columns: displayCols,
    capabilities: {
      category: Boolean(resolvedSource.device_category),
      brand: Boolean(resolvedSource.brand || rawCols.includes("brand")),
      problem: Boolean(resolvedSource.problem),
      status: Boolean(resolvedSource.repair_status),
      barrier: Boolean(resolvedSource.repair_barrier),
      date: hasValidDate,
      year: hasValidYear,
    },
  };
}

export function generateInsights(rows, capabilities) {
  if (!rows.length) {
    return [
      {
        title: "No Matching Records",
        detail: "Adjust or reset your filters or search query to generate insights for this dataset slice.",
        tone: "warning",
      },
    ];
  }

  const insights = [];
  const total = rows.length;

  if (capabilities.status) {
    const succeeded = rows.filter((r) => r.repair_status === "Succeeded").length;
    const partial = rows.filter((r) => r.repair_status === "Partial").length;
    const failed = rows.filter((r) => r.repair_status === "Failed").length;
    const rate = (succeeded / total) * 100;
    const tone = rate >= 65 ? "positive" : rate >= 45 ? "warning" : "alert";
    insights.push({
      title: `Overall Repair Success Rate: ${rate.toFixed(1)}%`,
      detail: `Out of ${total.toLocaleString()} filtered attempts, ${succeeded.toLocaleString()} succeeded, ${partial.toLocaleString()} were partial/repairable, and ${failed.toLocaleString()} ended unrepairable (${((failed / total) * 100).toFixed(1)}% failure rate).`,
      tone,
    });
  }

  if (capabilities.problem) {
    const probCounts = countBy(rows, (r) => r.problem);
    if (probCounts.length) {
      const [topProb, topCount] = probCounts[0];
      const share = ((topCount / total) * 100).toFixed(1);
      let driverNote = "";
      if (capabilities.brand) {
        const brandCounts = countBy(
          rows.filter((r) => r.problem === topProb),
          (r) => r.brand
        );
        if (brandCounts.length && brandCounts[0][0] !== "Generic / Other") {
          driverNote = `, led by ${brandCounts[0][0]}`;
        }
      } else if (capabilities.category) {
        const catCounts = countBy(
          rows.filter((r) => r.problem === topProb),
          (r) => r.device_category
        );
        if (catCounts.length) {
          driverNote = `, driven most heavily by ${catCounts[0][0]} devices`;
        }
      }
      insights.push({
        title: `Leading Failure Mode: ${topProb}`,
        detail: `${topProb} accounts for ${topCount.toLocaleString()} repairs (${share}% of filtered volume)${driverNote}.`,
        tone: "info",
      });
    }
  }

  if (capabilities.barrier) {
    const obstacleRows = rows.filter((r) => !isBenignBarrier(r.repair_barrier));
    if (obstacleRows.length) {
      const bCounts = countBy(obstacleRows, (r) => r.repair_barrier);
      const [topBarrier, topBCount] = bCounts[0];
      const share = ((topBCount / obstacleRows.length) * 100).toFixed(1);
      insights.push({
        title: `Top Systemic Obstacle: ${topBarrier}`,
        detail: `Among ${obstacleRows.length.toLocaleString()} repairs encountering documented friction, "${topBarrier}" represents ${share}% (${topBCount.toLocaleString()} cases).`,
        tone: "alert",
      });
    }
  }

  if (capabilities.category && capabilities.status) {
    const grouped = new Map();
    for (const r of rows) {
      const entry = grouped.get(r.device_category) || { total: 0, ok: 0 };
      entry.total += 1;
      if (r.repair_status === "Succeeded") entry.ok += 1;
      grouped.set(r.device_category, entry);
    }
    const minSample = Math.max(3, Math.floor(total * 0.03));
    const eligible = Array.from(grouped.entries())
      .filter(([, v]) => v.total >= minSample)
      .map(([cat, v]) => ({ cat, total: v.total, rate: v.ok / v.total }));

    if (eligible.length >= 2) {
      eligible.sort((a, b) => b.rate - a.rate || b.total - a.total);
      const best = eligible[0];
      const worst = eligible[eligible.length - 1];
      const gap = ((best.rate - worst.rate) * 100).toFixed(1);
      insights.push({
        title: `Category Repairability Gap: ${gap} Percentage Points`,
        detail: `${best.cat} leads with a ${(best.rate * 100).toFixed(1)}% success rate (n=${best.total}), while ${worst.cat} lags at ${(worst.rate * 100).toFixed(1)}% (n=${worst.total}).`,
        tone: "warning",
      });
    }
  }

  if (capabilities.barrier) {
    const obstacleRows = rows.filter((r) => !isBenignBarrier(r.repair_barrier));
    if (obstacleRows.length) {
      const topB = countBy(obstacleRows, (r) => r.repair_barrier)[0][0].toLowerCase();
      let rec = "Target design-for-repair advocacy and technician training toward the highest-volume category bottlenecks.";
      if (topB.includes("part") || topB.includes("discontinued")) {
        rec = "Prioritize spare-part inventory pooling and modular third-party component sourcing for high-failure assemblies.";
      } else if (topB.includes("glue") || topB.includes("screw") || topB.includes("tool")) {
        rec = "Standardize fastener kits, adhesive-softening SOPs, and teardown checklists to cut disassembly failures.";
      } else if (topB.includes("manual") || topB.includes("schematic")) {
        rec = "Publish open diagnostic schematics and board-level troubleshooting guides for the top failure categories.";
      } else if (topB.includes("cost")) {
        rec = "Bundle high-wear component replacements (batteries, charging ports) to keep repair cost well below replacement value.";
      }
      insights.push({
        title: "Recommended Intervention",
        detail: rec,
        tone: "positive",
      });
    }
  }

  return insights.slice(0, 5);
}

export function countBy(rows, keyFn) {
  const map = new Map();
  for (const r of rows) {
    const key = keyFn(r);
    map.set(key, (map.get(key) || 0) + 1);
  }
  return Array.from(map.entries()).sort((a, b) => b[1] - a[1]);
}

export function rowsToCsv(rows, columns) {
  const escapeCell = (val) => {
    const str = val === null || val === undefined ? "" : String(val);
    if (/[",\r\n]/.test(str)) {
      return `"${str.replace(/"/g, '""')}"`;
    }
    return str;
  };
  const header = columns.map(escapeCell).join(",");
  const lines = rows.map((row) => columns.map((col) => escapeCell(row[col])).join(","));
  return [header, ...lines].join("\r\n");
}
