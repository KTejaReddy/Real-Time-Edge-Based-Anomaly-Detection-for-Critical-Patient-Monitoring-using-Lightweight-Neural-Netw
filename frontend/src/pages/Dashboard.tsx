import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  Area,
  AreaChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Card, CardHeader, Gauge, SeverityBadge, Spinner, Stat, StatusBadge } from "../components/ui";
import { api } from "../lib/api";
import { fmtNum, fmtTime, timeAgo } from "../lib/format";
import type { Alert, AlertTimelineRow, AnomalyDistributionRow, DashboardSummary, VitalsReading } from "../lib/types";
import { useRealtime } from "../lib/useRealtime";

function KpiCard({ label, value, unit, sub }: { label: string; value: number; unit?: string; sub?: string }) {
  return (
    <Card className="kpi-card">
      <p className="kpi-label">{label}</p>
      <p className="kpi-value">
        {fmtNum(value)}
        {unit ? <span className="kpi-unit">{unit}</span> : null}
      </p>
      {sub ? <p className="kpi-delta neutral">• {sub}</p> : <p className="kpi-delta neutral">• live</p>}
    </Card>
  );
}

export function Dashboard() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [timeline, setTimeline] = useState<AlertTimelineRow[]>([]);
  const [anomalies, setAnomalies] = useState<AnomalyDistributionRow[]>([]);
  const [latestAlerts, setLatestAlerts] = useState<Alert[]>([]);
  const [vitals, setVitals] = useState<VitalsReading[]>([]);

  const load = async () => {
    try {
      const [s, tl, an, al, vt] = await Promise.all([
        api.get<DashboardSummary>("/dashboard/summary"),
        api.get<AlertTimelineRow[]>("/analytics/alert-timeline?days=14"),
        api.get<AnomalyDistributionRow[]>("/analytics/anomaly-distribution"),
        api.get<{ items: Alert[] }>("/alerts?page_size=6"),
        api.get<VitalsReading[]>("/vitals/latest?limit=100"),
      ]);
      setSummary(s);
      setTimeline(tl);
      setAnomalies(an);
      setLatestAlerts(al.items);
      setVitals(vt);
    } catch {
      /* dashboard degrades gracefully when backend is down */
    }
  };

  useEffect(() => {
    void load();
  }, []);

  useRealtime(["vitals", "alerts"], (msg) => {
    const { event, data } = msg;
    if (event === "vitals_update") {
      const v = data as VitalsReading;
      setVitals((prev) => {
        const next = prev.filter((p) => p.patient_id !== v.patient_id);
        return [v, ...next].slice(0, 100);
      });
    } else if (event === "alert_created") {
      void load();
    }
  });

  const spark = useMemo(
    () =>
      timeline.map((r) => ({
        name: r.date.slice(5),
        total: r.total,
        critical: r.critical,
      })),
    [timeline],
  );

  const anomalyData = useMemo(
    () => (anomalies.length ? anomalies : [{ type: "no data", count: 1 }]),
    [anomalies],
  );

  if (!summary) {
    return (
      <div className="page">
        <Spinner label="Loading dashboard…" />
      </div>
    );
  }

  const livePatients = vitals.slice(0, 6);

  return (
    <div className="page">
      <section className="kpi-grid">
        <KpiCard label="Patients Online" value={summary.patients_online} sub="currently monitored" />
        <KpiCard label="Critical Patients" value={summary.critical_patients} sub={summary.critical_patients ? "immediate attention" : "none right now"} />
        <KpiCard label="Edge Devices" value={summary.edge_devices} sub={`${summary.offline_devices} offline`} />
        <KpiCard label="Alerts Today" value={summary.today_alerts} sub={`${summary.emergency_alerts} critical`} />
        <KpiCard label="AI Accuracy" value={summary.ai_accuracy} unit="%" sub={summary.kpis[0]?.trend === "up" ? "trending up" : "live"} />
        <KpiCard label="Avg Inference" value={summary.avg_inference_ms} unit="ms" sub="per window at edge" />
        <KpiCard label="Bandwidth Saved" value={summary.bandwidth_saved_mb} unit="MB" sub="today" />
        <KpiCard label="Cloud Reqs Saved" value={summary.cloud_requests_saved} sub="requests avoided today" />
      </section>

      <div className="grid-2">
        <Card>
          <CardHeader title="Alert Timeline" subtitle="Last 14 days" />
          <div className="chart">
            <ResponsiveContainer width="100%" height={260}>
              <AreaChart data={spark} margin={{ top: 8, right: 8, left: -18, bottom: 0 }}>
                <defs>
                  <linearGradient id="gTotal" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#22d3ee" stopOpacity={0.45} />
                    <stop offset="100%" stopColor="#22d3ee" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="gCrit" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#f43f5e" stopOpacity={0.6} />
                    <stop offset="100%" stopColor="#f43f5e" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                <XAxis dataKey="name" stroke="#475569" fontSize={11} tickLine={false} />
                <YAxis stroke="#475569" fontSize={11} tickLine={false} />
                <Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #1e293b", borderRadius: 10, fontSize: 12 }} />
                <Area type="monotone" dataKey="total" stroke="#22d3ee" fill="url(#gTotal)" strokeWidth={2} name="Total" />
                <Area type="monotone" dataKey="critical" stroke="#f43f5e" fill="url(#gCrit)" strokeWidth={2} name="Critical" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card>
          <CardHeader title="Anomaly Distribution" subtitle="Detected at the edge" />
          <div className="chart">
            <ResponsiveContainer width="100%" height={260}>
              <PieChart>
                <Pie data={anomalyData} dataKey="count" nameKey="type" cx="50%" cy="50%" innerRadius={55} outerRadius={90} paddingAngle={3}>
                  {anomalyData.map((entry, i) => (
                    <Cell key={entry.type} fill={["#22d3ee", "#a78bfa", "#34d399", "#fb923c", "#f43f5e", "#38bdf8", "#facc15", "#f472b6"][i % 8]} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #1e293b", borderRadius: 10, fontSize: 12 }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="legend">
            {anomalyData.slice(0, 6).map((a, i) => (
              <span key={a.type} className="legend-item">
                <i style={{ background: ["#22d3ee", "#a78bfa", "#34d399", "#fb923c", "#f43f5e", "#38bdf8"][i % 6] }} />
                {a.type.replaceAll("_", " ")} · {a.count}
              </span>
            ))}
          </div>
        </Card>
      </div>

      <div className="grid-3">
        <Card>
          <CardHeader title="Live Patient Vitals" subtitle="Latest readings per patient" action={<Link className="link-btn" to="/patients">View all →</Link>} />
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Patient</th>
                  <th>HR</th>
                  <th>SpO₂</th>
                  <th>Status</th>
                  <th>Time</th>
                </tr>
              </thead>
              <tbody>
                {livePatients.length === 0 ? (
                  <tr><td colSpan={5} className="muted center">No telemetry yet — start the simulator</td></tr>
                ) : (
                  livePatients.map((v) => (
                    <tr key={`${v.patient_id}-${v.measured_at}`}>
                      <td className="strong">#{v.patient_id}</td>
                      <td className={v.hr != null && (v.hr < 60 || v.hr > 100) ? "tone-warn" : ""}>{fmtNum(v.hr, 0)}</td>
                      <td className={v.spo2 != null && v.spo2 < 92 ? "tone-warn" : ""}>{fmtNum(v.spo2, 0)}%</td>
                      <td>
                        <StatusBadge value={v.anomaly ? "critical" : "stable"}>{v.anomaly ? "ANOMALY" : "OK"}</StatusBadge>
                      </td>
                      <td className="muted">{fmtTime(v.measured_at)}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </Card>

        <Card>
          <CardHeader title="Latest Alerts" subtitle="Most recent events" action={<Link className="link-btn" to="/alerts">All alerts →</Link>} />
          <div className="alert-feed">
            {latestAlerts.length === 0 ? <p className="muted center pad">No alerts yet</p> : null}
            {latestAlerts.map((a) => (
              <Link key={a.id} to="/alerts" className="feed-item">
                <SeverityBadge value={a.severity} />
                <div className="feed-body">
                  <p className="strong">{a.alert_type.replaceAll("_", " ")}</p>
                  <p className="muted">{a.message.slice(0, 60)}</p>
                </div>
                <time className="muted">{timeAgo(a.created_at)}</time>
              </Link>
            ))}
          </div>
        </Card>

        <Card>
          <CardHeader title="Edge Infrastructure" subtitle="Live resource gauges" />
          <div className="gauge-stack">
            <Gauge label="Avg CPU" value={summary.cpu_usage} color="#22d3ee" />
            <Gauge label="Avg Memory" value={summary.ram_usage} color="#a78bfa" />
            <Gauge label="Avg Battery" value={summary.avg_battery} color="#34d399" />
            <Gauge label="Hospital Occupancy" value={summary.hospital_occupancy} color="#fb923c" />
          </div>
          <div className="mini-stats">
            <Stat label="Offline devices" value={summary.offline_devices} sub={summary.offline_devices === 0 ? "all connected" : "attention needed"} tone={summary.offline_devices === 0 ? "#34d399" : "#f43f5e"} />
            <Stat label="Emergency alerts" value={summary.emergency_alerts} sub="today" />
          </div>
        </Card>
      </div>
    </div>
  );
}
