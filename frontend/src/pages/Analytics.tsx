import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Card, CardHeader, EmptyState, Spinner } from "../components/ui";
import { api } from "../lib/api";
import { fmtNum, timeAgo } from "../lib/format";
import type { BandwidthRow, DeviceHealthRow, ModelAccuracyRow, OccupancyResponse } from "../lib/types";

const TOOLTIP = { background: "#0f172a", border: "1px solid #1e293b", borderRadius: 10, fontSize: 12 } as const;

export function Analytics() {
  const [occupancy, setOccupancy] = useState<OccupancyResponse | null>(null);
  const [bandwidth, setBandwidth] = useState<BandwidthRow[]>([]);
  const [devices, setDevices] = useState<DeviceHealthRow[]>([]);
  const [models, setModels] = useState<ModelAccuracyRow[]>([]);

  useEffect(() => {
    void Promise.all([
      api.get<OccupancyResponse>("/analytics/hospital-occupancy").then(setOccupancy),
      api.get<BandwidthRow[]>("/analytics/bandwidth-savings?days=14").then(setBandwidth),
      api.get<DeviceHealthRow[]>("/analytics/device-health").then(setDevices),
      api.get<ModelAccuracyRow[]>("/analytics/model-accuracy").then(setModels),
    ]).catch(() => undefined);
  }, []);

  const wardData = Object.entries(occupancy?.wards ?? {}).map(([name, w]) => ({
    name,
    occupied: w.occupied,
    critical: w.critical,
  }));

  if (!occupancy) {
    return <div className="page"><Spinner label="Loading analytics…" /></div>;
  }

  const occupied = wardData.reduce((s, w) => s + w.occupied, 0);
  const criticalCount = wardData.reduce((s, w) => s + w.critical, 0);

  return (
    <div className="page">
      <div className="grid-2">
        <Card>
          <CardHeader title="Hospital Occupancy" subtitle={`${occupied}/${occupancy.total_beds} beds occupied · ${criticalCount} critical`} />
          <div className="chart">
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={wardData} margin={{ top: 8, right: 8, left: -18, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                <XAxis dataKey="name" stroke="#475569" fontSize={11} tickLine={false} />
                <YAxis stroke="#475569" fontSize={11} tickLine={false} />
                <Tooltip contentStyle={TOOLTIP} />
                <Bar dataKey="occupied" fill="#22d3ee" radius={[4, 4, 0, 0]} name="Occupied" />
                <Bar dataKey="critical" fill="#f43f5e" radius={[4, 4, 0, 0]} name="Critical" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card>
          <CardHeader title="Bandwidth Savings" subtitle="Edge filtering vs. cloud upload (14 days)" />
          <div className="chart">
            <ResponsiveContainer width="100%" height={260}>
              <LineChart data={bandwidth} margin={{ top: 8, right: 8, left: -18, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                <XAxis dataKey="date" stroke="#475569" fontSize={10} tickLine={false} tickFormatter={(d: string) => d.slice(5)} />
                <YAxis stroke="#475569" fontSize={11} tickLine={false} />
                <Tooltip contentStyle={TOOLTIP} />
                <Line type="monotone" dataKey="bandwidth_saved_mb" stroke="#34d399" strokeWidth={2} dot={false} name="MB saved" />
                <Line type="monotone" dataKey="cloud_samples" stroke="#22d3ee" strokeWidth={2} dot={false} name="Cloud samples" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      <div className="grid-2">
        <Card>
          <CardHeader title="Model Accuracy" subtitle="Registered edge models" />
          {models.length === 0 ? (
            <EmptyState title="No models" hint="Register trained models to see benchmarks." />
          ) : (
            <div className="chart">
              <ResponsiveContainer width="100%" height={260}>
                <BarChart data={models} margin={{ top: 8, right: 8, left: -18, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                  <XAxis dataKey="name" stroke="#475569" fontSize={11} tickLine={false} />
                  <YAxis domain={[0, 100]} stroke="#475569" fontSize={11} tickLine={false} />
                  <Tooltip contentStyle={TOOLTIP} />
                  <Bar dataKey="accuracy" name="Accuracy %" radius={[4, 4, 0, 0]}>
                    {models.map((m, i) => (
                      <Cell key={m.name} fill={["#22d3ee", "#a78bfa", "#34d399", "#fb923c", "#f43f5e"][i % 5]} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>

        <Card>
          <CardHeader title="Device Health" subtitle={`${devices.length} edge devices`} />
          {devices.length === 0 ? (
            <EmptyState title="No devices" />
          ) : (
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr><th>Device</th><th>Battery</th><th>CPU</th><th>Mem</th><th>Signal</th><th>Last seen</th></tr>
                </thead>
                <tbody>
                  {devices.slice(0, 8).map((d) => (
                    <tr key={d.device_id}>
                      <td>
                        <span className="strong">{d.name}</span>
                        <span className="mono muted xs block">{d.device_id}</span>
                      </td>
                      <td className="mono" style={{ color: d.battery < 20 ? "#f43f5e" : "#34d399" }}>{fmtNum(d.battery, 0)}%</td>
                      <td className="mono">{fmtNum(d.cpu, 0)}%</td>
                      <td className="mono">{fmtNum(d.memory, 0)}%</td>
                      <td className="mono">{d.signal} dBm</td>
                      <td className="muted">{timeAgo(d.last_seen)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
