import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Badge, Card, CardHeader, EmptyState, Spinner, StatusBadge } from "../components/ui";
import { api } from "../lib/api";
import { fmtDateTime, fmtNum, initials, SEVERITY_COLORS } from "../lib/format";
import type { Alert, PatientDetail, VitalsReading, WsMessage } from "../lib/types";
import { useRealtime } from "../lib/useRealtime";

function VitalChart({ title, data, field, color, unit, domain, fmt }: {
  title: string;
  data: VitalsReading[];
  field: "hr" | "spo2" | "temperature" | "respiration" | "systolic" | "diastolic";
  color: string;
  unit?: string;
  domain?: [number, number];
  fmt?: (v: number) => string;
}) {
  const rows = data.map((d) => ({
    t: new Date(d.measured_at).toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" }),
    v: d[field],
  }));
  return (
    <Card className="vital-chart">
      <CardHeader title={title} subtitle={unit ? `Unit: ${unit}` : undefined} />
      <div className="chart" style={{ height: 170 }}>
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={rows} margin={{ top: 5, right: 5, left: -22, bottom: 0 }}>
            <XAxis dataKey="t" stroke="#475569" fontSize={10} tickLine={false} minTickGap={40} />
            <YAxis stroke="#475569" fontSize={10} tickLine={false} domain={domain} tickFormatter={fmt} />
            <Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #1e293b", borderRadius: 10, fontSize: 12 }} />
            <Line type="monotone" dataKey="v" stroke={color} strokeWidth={2} dot={false} isAnimationActive={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}

export function PatientDetailPage() {
  const { id } = useParams();
  const patientId = Number(id);
  const [patient, setPatient] = useState<PatientDetail | null>(null);
  const [history, setHistory] = useState<VitalsReading[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [windowS, setWindowS] = useState(600);

  const load = async () => {
    try {
      const [p, h, a] = await Promise.all([
        api.get<PatientDetail>(`/patients/${patientId}`),
        api.get<VitalsReading[]>(`/vitals/patient/${patientId}?window_s=${windowS}&limit=300`),
        api.get<{ items: Alert[] }>(`/alerts?patient_id=${patientId}&page_size=20`),
      ]);
      setPatient(p);
      setHistory(h);
      setAlerts(a.items);
    } catch {
      /* handled below */
    }
  };

  useEffect(() => {
    void load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [patientId, windowS]);

  useRealtime(["vitals", "alerts"], (msg: WsMessage) => {
    if (msg.event === "vitals_update" && (msg.data as VitalsReading).patient_id === patientId) {
      const v = msg.data as VitalsReading;
      setHistory((prev) => [...prev.slice(-299), v]);
      setPatient((prev) => (prev ? { ...prev, latest_vitals: v } : prev));
    }
    if (msg.event === "alert_created") void load();
  });

  const v = patient?.latest_vitals;

  if (!Number.isInteger(patientId) || patientId <= 0) {
    return (
      <div className="page">
        <EmptyState icon="⊘" title="Invalid patient" hint="No patient selected — go back to the patient list." />
        <Link className="btn btn-ghost" to="/patients">← Back to patients</Link>
      </div>
    );
  }

  if (!patient) {
    return <div className="page"><Spinner label="Loading patient…" /></div>;
  }

  return (
    <div className="page">
      <Link to="/patients" className="back-link">← Back to patients</Link>

      <div className="patient-head">
        <div className="cell-user lg">
          <div className={`avatar xl ${patient.status === "critical" ? "danger" : ""}`}>{initials(`${patient.first_name} ${patient.last_name}`)}</div>
          <div>
            <h2>{patient.first_name} {patient.last_name}</h2>
            <p className="muted">{patient.mrn} · {patient.gender} · {patient.age ?? "?"}y · admitted {fmtDateTime(patient.admitted_at)}</p>
            <div className="chip-row">
              <StatusBadge value={patient.status} />
              <Badge>{patient.ward} · {patient.room}-{patient.bed}</Badge>
              <Badge color={patient.open_alerts ? "#f43f5e" : "#64748b"}>{patient.open_alerts} open alerts</Badge>
              <Badge color={patient.device_count ? "#34d399" : "#64748b"}>{patient.device_count} device{patient.device_count === 1 ? "" : "s"}</Badge>
            </div>
          </div>
        </div>
        <div className="risk-box">
          <span>Risk score</span>
          <strong style={{ color: patient.risk_score >= 0.7 ? "#f43f5e" : patient.risk_score >= 0.4 ? "#fb923c" : "#34d399" }}>
            {(patient.risk_score * 100).toFixed(0)}
          </strong>
          <small>/ 100</small>
        </div>
      </div>

      {!v ? (
        <Card><EmptyState title="No telemetry yet" hint="This patient has not streamed vitals. Start the simulator or MQTT bridge." /></Card>
      ) : (
        <div className="vital-grid">
          <div className="vital-tile" style={{ "--v-c": "#f43f5e" } as React.CSSProperties}>
            <span>Heart rate</span>
            <strong>{fmtNum(v.hr, 0)} <i>bpm</i></strong>
            <small className={v.hr != null && (v.hr < 60 || v.hr > 100) ? "warn-text" : ""}>{v.hr != null && (v.hr < 60 || v.hr > 100) ? "Outside normal range" : "Within normal range"}</small>
          </div>
          <div className="vital-tile" style={{ "--v-c": "#38bdf8" } as React.CSSProperties}>
            <span>SpO₂</span>
            <strong>{fmtNum(v.spo2, 0)} <i>%</i></strong>
            <small className={v.spo2 != null && v.spo2 < 92 ? "warn-text" : ""}>{v.spo2 != null && v.spo2 < 92 ? "Hypoxemia risk" : "Oxygenation OK"}</small>
          </div>
          <div className="vital-tile" style={{ "--v-c": "#fb923c" } as React.CSSProperties}>
            <span>Temperature</span>
            <strong>{fmtNum(v.temperature, 1)} <i>°C</i></strong>
            <small className={v.temperature != null && (v.temperature < 36 || v.temperature > 38) ? "warn-text" : ""}>{v.temperature != null && (v.temperature < 36 || v.temperature > 38) ? "Fever / hypothermia" : "Normothermic"}</small>
          </div>
          <div className="vital-tile" style={{ "--v-c": "#a78bfa" } as React.CSSProperties}>
            <span>Respiration</span>
            <strong>{fmtNum(v.respiration, 0)} <i>rpm</i></strong>
            <small className={v.respiration != null && (v.respiration < 12 || v.respiration > 20) ? "warn-text" : ""}>{v.respiration != null && (v.respiration < 12 || v.respiration > 20) ? "Respiratory distress" : "Within range"}</small>
          </div>
          <div className="vital-tile" style={{ "--v-c": "#34d399" } as React.CSSProperties}>
            <span>Blood pressure</span>
            <strong>{fmtNum(v.systolic, 0)} <i>/ {fmtNum(v.diastolic, 0)}</i></strong>
            <small className={v.systolic != null && (v.systolic < 90 || v.systolic > 140) ? "warn-text" : ""}>{v.systolic != null && (v.systolic < 90 || v.systolic > 140) ? "BP outside range" : "Within range"}</small>
          </div>
          <div className="vital-tile" style={{ "--v-c": "#facc15" } as React.CSSProperties}>
            <span>Stress index</span>
            <strong>{fmtNum(v.stress_index, 2)}</strong>
            <small className={v.stress_index != null && v.stress_index > 0.6 ? "warn-text" : ""}>{v.anomaly ? "Anomaly flagged" : "No anomaly"}</small>
          </div>
        </div>
      )}

      <div className="toolbar">
        <div className="toolbar-left">
          <strong>Vitals history</strong>
        </div>
        <select value={windowS} onChange={(e) => setWindowS(Number(e.target.value))}>
          <option value={300}>Last 5 min</option>
          <option value={600}>Last 10 min</option>
          <option value={1800}>Last 30 min</option>
          <option value={3600}>Last hour</option>
        </select>
      </div>

      {history.length > 0 ? (
        <div className="grid-2">
          <VitalChart title="Heart Rate" data={history} field="hr" color="#f43f5e" unit="bpm" domain={[40, 160]} />
          <VitalChart title="SpO₂" data={history} field="spo2" color="#38bdf8" unit="%" domain={[80, 100]} />
          <VitalChart title="Temperature" data={history} field="temperature" color="#fb923c" unit="°C" domain={[34, 41]} />
          <VitalChart title="Respiration" data={history} field="respiration" color="#a78bfa" unit="rpm" domain={[8, 30]} />
        </div>
      ) : (
        <Card><EmptyState title="No history in this window" hint="Extend the time window above." /></Card>
      )}

      <Card>
        <CardHeader title="Alert History" subtitle={`${alerts.length} alerts for this patient`} />
        {alerts.length === 0 ? (
          <p className="muted pad">No alerts recorded.</p>
        ) : (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr><th>Time</th><th>Type</th><th>Severity</th><th>Status</th><th>Message</th></tr>
              </thead>
              <tbody>
                {alerts.map((a) => (
                  <tr key={a.id}>
                    <td className="muted">{fmtDateTime(a.created_at)}</td>
                    <td className="strong">{a.alert_type.replaceAll("_", " ")}</td>
                    <td>
                      <span className="sev-badge" style={{ "--sev-color": SEVERITY_COLORS[a.severity] } as React.CSSProperties}>
                        <span className="dot" />{a.severity.toUpperCase()}
                      </span>
                    </td>
                    <td><StatusBadge value={a.status} /></td>
                    <td className="muted">{a.message}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {patient.allergies.length > 0 || patient.conditions.length > 0 || patient.medications.length > 0 ? (
        <div className="grid-3">
          {patient.allergies.length > 0 ? (
            <Card>
              <CardHeader title="Allergies" />
              <div className="chip-row">{patient.allergies.map((x) => <Badge key={x} color="#f43f5e">{x}</Badge>)}</div>
            </Card>
          ) : null}
          {patient.conditions.length > 0 ? (
            <Card>
              <CardHeader title="Conditions" />
              <div className="chip-row">{patient.conditions.map((x) => <Badge key={x}>{x}</Badge>)}</div>
            </Card>
          ) : null}
          {patient.medications.length > 0 ? (
            <Card>
              <CardHeader title="Medications" />
              <div className="chip-row">{patient.medications.map((x) => <Badge key={x} color="#a78bfa">{x}</Badge>)}</div>
            </Card>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}
