import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ComposedChart,
  Legend,
  Line,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { countBy, isBenignBarrier, OUTCOME_COLORS } from "../utils/dataUtils";

const TOOLTIP_STYLE = {
  backgroundColor: "#0f172a",
  border: "1px solid rgba(56, 189, 248, 0.4)",
  borderRadius: "10px",
  color: "#f8fafc",
  fontSize: "12px",
};

function buildTrendsSeries(rows, capabilities) {
  if (!capabilities.date && !capabilities.year) return [];

  const buckets = new Map();
  const validDates = rows.filter((r) => r.repair_date);
  let useQuarter = false;
  if (capabilities.date && validDates.length >= 2) {
    const years = new Set(validDates.map((r) => r.repair_date.slice(0, 4)));
    useQuarter = years.size >= 2;
  }

  for (const r of rows) {
    let key = null;
    if (capabilities.date && r.repair_date) {
      const y = r.repair_date.slice(0, 4);
      const m = Number(r.repair_date.slice(5, 7));
      if (useQuarter) {
        const q = Math.ceil(m / 3);
        key = `${y} Q${q}`;
      } else {
        key = r.repair_date.slice(0, 7);
      }
    } else if (capabilities.year && r.year !== null) {
      key = String(r.year);
    }

    if (!key) continue;
    const entry = buckets.get(key) || { period: key, volume: 0, succeeded: 0 };
    entry.volume += 1;
    if (r.repair_status === "Succeeded") entry.succeeded += 1;
    buckets.set(key, entry);
  }

  return Array.from(buckets.values())
    .sort((a, b) => a.period.localeCompare(b.period))
    .map((b) => ({
      ...b,
      successRate: Number(((b.succeeded / b.volume) * 100).toFixed(1)),
    }));
}

export default function ChartsGrid({ rows, capabilities }) {
  const problemsData = countBy(rows, (r) => r.problem)
    .slice(0, 10)
    .map(([name, count]) => ({ name, count }));

  const outcomesData = countBy(rows, (r) => r.repair_status).map(([name, value]) => ({
    name,
    value,
    color: OUTCOME_COLORS[name] || "#38BDF8",
  }));
  const succeededCnt = rows.filter((r) => r.repair_status === "Succeeded").length;
  const successRate = rows.length ? ((succeededCnt / rows.length) * 100).toFixed(1) : "0.0";

  const obstacleRows = rows.filter((r) => !isBenignBarrier(r.repair_barrier));
  const benignCount = rows.length - obstacleRows.length;
  const barriersData = countBy(obstacleRows, (r) => r.repair_barrier)
    .slice(0, 10)
    .map(([name, count]) => ({ name, count }));

  const trendsData = buildTrendsSeries(rows, capabilities);

  return (
    <section className="charts-grid">
      {/* 1. Common Problems / Faults */}
      <div className="panel-card">
        <div className="panel-head">
          <h3 className="panel-title">Common Problems / Faults</h3>
          <span className="panel-note">Top 10 reported issues</span>
        </div>
        {capabilities.problem ? (
          <div className="chart-wrap">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={problemsData} layout="vertical" margin={{ top: 6, right: 24, left: 12, bottom: 6 }}>
                <CartesianGrid stroke="rgba(148, 163, 184, 0.12)" horizontal={false} />
                <XAxis type="number" stroke="#94a3b8" fontSize={11} />
                <YAxis type="category" dataKey="name" width={155} stroke="#cbd5e1" fontSize={11} />
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Bar dataKey="count" name="Repairs" fill="#38bdf8" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        ) : (
          <div className="empty-state">No problem / fault column detected in this dataset.</div>
        )}
      </div>

      {/* 2. Repair Outcomes Breakdown */}
      <div className="panel-card">
        <div className="panel-head">
          <h3 className="panel-title">Repair Outcomes Breakdown</h3>
          <span className="panel-note">Succeeded vs. partial & failed</span>
        </div>
        {capabilities.status ? (
          <div className="chart-wrap">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={outcomesData}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="46%"
                  innerRadius={62}
                  outerRadius={98}
                  paddingAngle={3}
                  stroke="#0b1120"
                  strokeWidth={2}
                >
                  {outcomesData.map((entry) => (
                    <Cell key={entry.name} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Legend verticalAlign="bottom" height={32} iconType="circle" />
              </PieChart>
            </ResponsiveContainer>
            <div className="donut-center">
              <div className="donut-center-val">{successRate}%</div>
              <div className="donut-center-sub">Succeeded</div>
            </div>
          </div>
        ) : (
          <div className="empty-state">No repair status / outcome column detected in this dataset.</div>
        )}
      </div>

      {/* 3. Common Repair Barriers */}
      <div className="panel-card">
        <div className="panel-head">
          <h3 className="panel-title">Common Repair Barriers</h3>
          {benignCount > 0 && (
            <span className="panel-note">Excludes {benignCount.toLocaleString()} smooth repairs</span>
          )}
        </div>
        {!capabilities.barrier ? (
          <div className="empty-state">No repair barrier column detected in this dataset.</div>
        ) : barriersData.length === 0 ? (
          <div className="empty-state">All filtered records report smooth repairs with no barriers.</div>
        ) : (
          <div className="chart-wrap">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={barriersData} layout="vertical" margin={{ top: 6, right: 24, left: 12, bottom: 6 }}>
                <CartesianGrid stroke="rgba(148, 163, 184, 0.12)" horizontal={false} />
                <XAxis type="number" stroke="#94a3b8" fontSize={11} />
                <YAxis type="category" dataKey="name" width={165} stroke="#cbd5e1" fontSize={11} />
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Bar dataKey="count" name="Obstacle Reports" fill="#f97316" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      {/* 4. Repair Trends Over Time */}
      <div className="panel-card">
        <div className="panel-head">
          <h3 className="panel-title">Repair Trends Over Time</h3>
          <span className="panel-note">Volume & success rate %</span>
        </div>
        {trendsData.length > 0 ? (
          <div className="chart-wrap">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={trendsData} margin={{ top: 10, right: 10, left: 0, bottom: 8 }}>
                <CartesianGrid stroke="rgba(148, 163, 184, 0.12)" vertical={false} />
                <XAxis dataKey="period" stroke="#94a3b8" fontSize={11} />
                <YAxis yAxisId="left" stroke="#94a3b8" fontSize={11} />
                <YAxis yAxisId="right" orientation="right" domain={[0, 100]} stroke="#34d399" fontSize={11} />
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Legend verticalAlign="bottom" height={30} />
                <Bar
                  yAxisId="left"
                  dataKey="volume"
                  name="Repair Volume"
                  fill="rgba(56, 189, 248, 0.45)"
                  stroke="#38bdf8"
                  radius={[4, 4, 0, 0]}
                />
                <Line
                  yAxisId="right"
                  type="monotone"
                  dataKey="successRate"
                  name="Success Rate (%)"
                  stroke="#10b981"
                  strokeWidth={2.5}
                  dot={{ r: 3, fill: "#34d399" }}
                />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        ) : (
          <div className="empty-state">
            No date or year column detected in this dataset — time-series trend chart is hidden.
          </div>
        )}
      </div>
    </section>
  );
}
