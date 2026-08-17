import { useEffect, useState } from "react";
import { Card, CardHeader, EmptyState, Gauge, Spinner, StatusBadge } from "../components/ui";
import { api } from "../lib/api";
import { fmtNum, timeAgo } from "../lib/format";
import type { EdgeDevice, Page, WsMessage } from "../lib/types";
import { useRealtime } from "../lib/useRealtime";

export function Devices() {
  const [page, setPage] = useState<Page<EdgeDevice> | null>(null);
  const [status, setStatus] = useState("");

  const load = async () => {
    const params = new URLSearchParams({ page: "1", page_size: "100" });
    if (status) params.set("status", status);
    const res = await api.get<Page<EdgeDevice>>(`/devices?${params.toString()}`);
    setPage(res);
  };

  useEffect(() => {
    void load().catch(() => undefined);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [status]);

  useRealtime(["devices"], (msg: WsMessage) => {
    if (msg.event === "device_update" || msg.event === "device_offline") {
      void load().catch(() => undefined);
    }
  });

  const connected = page?.items.filter((d) => d.is_connected).length ?? 0;
  const offline = page?.items.filter((d) => !d.is_connected).length ?? 0;
  const avgBattery = page?.items.length
    ? page.items.reduce((s, d) => s + d.battery_percent, 0) / page.items.length
    : 0;

  return (
    <div className="page">
      <div className="kpi-grid kpi-grid-4">
        <Card className="kpi-card"><p className="kpi-label">Total Devices</p><p className="kpi-value">{page?.total ?? "…"}</p><p className="kpi-delta neutral">• registered fleet</p></Card>
        <Card className="kpi-card"><p className="kpi-label">Connected</p><p className="kpi-value" style={{ color: "#34d399" }}>{connected}</p><p className="kpi-delta neutral">• streaming</p></Card>
        <Card className="kpi-card"><p className="kpi-label">Offline</p><p className="kpi-value" style={{ color: offline ? "#f43f5e" : "#34d399" }}>{offline}</p><p className="kpi-delta neutral">• {offline ? "attention" : "none"}</p></Card>
        <Card className="kpi-card"><p className="kpi-label">Avg Battery</p><p className="kpi-value">{fmtNum(avgBattery, 0)}<span className="kpi-unit">%</span></p><p className="kpi-delta neutral">• fleet</p></Card>
      </div>

      <div className="toolbar">
        <div className="toolbar-left">
          <select value={status} onChange={(e) => setStatus(e.target.value)}>
            <option value="">All states</option>
            <option value="online">Online</option>
            <option value="offline">Offline</option>
            <option value="degraded">Degraded</option>
          </select>
        </div>
        <span className="muted">{page?.total ?? "…"} devices</span>
      </div>

      {!page ? (
        <Spinner label="Loading devices…" />
      ) : page.items.length === 0 ? (
        <Card><EmptyState title="No devices registered" hint="Register a device or run the simulator." /></Card>
      ) : (
        <Card className="no-pad">
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Device</th>
                  <th>Type</th>
                  <th>Location</th>
                  <th>Status</th>
                  <th>Battery</th>
                  <th>Signal</th>
                  <th>CPU</th>
                  <th>Mem</th>
                  <th>Power</th>
                  <th>Last seen</th>
                </tr>
              </thead>
              <tbody>
                {page.items.map((d) => (
                  <tr key={d.device_id} className={!d.is_connected ? "row-muted" : ""}>
                    <td>
                      <div className="cell-user">
                        <div className={`avatar ${d.edge_status === "offline" ? "" : "online"}`}>
                          <span className="dev-ico">◈</span>
                        </div>
                        <div>
                          <span className="strong">{d.name}</span>
                          <p className="mono muted xs">{d.device_id}</p>
                        </div>
                      </div>
                    </td>
                    <td className="muted">{d.device_type.replaceAll("_", " ")}</td>
                    <td className="muted">{d.location}</td>
                    <td><StatusBadge value={d.edge_status} /></td>
                    <td>
                      <div className="bar-cell">
                        <div className="bar"><i style={{ width: `${d.battery_percent}%`, background: d.battery_percent < 20 ? "#f43f5e" : "#34d399" }} /></div>
                        <span>{fmtNum(d.battery_percent, 0)}%</span>
                      </div>
                    </td>
                    <td className="mono">{d.signal_strength} dBm</td>
                    <td className="mono">{fmtNum(d.cpu_usage, 0)}%</td>
                    <td className="mono">{fmtNum(d.memory_usage, 0)}%</td>
                    <td className="mono">{fmtNum(d.power_mw, 0)} mW</td>
                    <td className="muted">{timeAgo(d.last_seen)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {page && page.items.length > 0 ? (
        <div className="grid-4">
          {page.items.slice(0, 4).map((d) => (
            <Card key={d.device_id}>
              <CardHeader title={d.name} subtitle={d.hardware_model} />
              <div className="gauge-stack">
                <Gauge label="Battery" value={d.battery_percent} color={d.battery_percent < 20 ? "#f43f5e" : "#34d399"} />
                <Gauge label="CPU" value={d.cpu_usage} color="#22d3ee" />
                <Gauge label="Memory" value={d.memory_usage} color="#a78bfa" />
              </div>
              <p className="muted xs pad-top">Firmware {d.firmware_version} · {d.mqtt_topic ?? "MQTT off"}</p>
            </Card>
          ))}
        </div>
      ) : null}
    </div>
  );
}
