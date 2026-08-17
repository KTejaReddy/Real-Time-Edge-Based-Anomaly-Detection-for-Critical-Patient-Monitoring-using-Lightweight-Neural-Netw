import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Card, EmptyState, Spinner, StatusBadge } from "../components/ui";
import { api } from "../lib/api";
import { cn, fmtNum, fmtTime } from "../lib/format";
import type { Alert, PatientSummary, Page } from "../lib/types";

const WARDS = ["ICU-1", "ICU-2", "CCU", "Cardiology", "Neurology", "General"];
const STATUSES = ["critical", "high_risk", "stable", "recovering", "discharged"];

export function Patients() {
  const [page, setPage] = useState<Page<PatientSummary> | null>(null);
  const [alerts, setAlerts] = useState<Record<number, Alert[]>>({});
  const [status, setStatus] = useState("");
  const [ward, setWard] = useState("");
  const [q, setQ] = useState("");
  const [debounced, setDebounced] = useState("");
  const [current, setCurrent] = useState(1);

  useEffect(() => {
    const t = setTimeout(() => setDebounced(q), 350);
    return () => clearTimeout(t);
  }, [q]);

  useEffect(() => {
    const params = new URLSearchParams({ page: String(current), page_size: "50" });
    if (status) params.set("status", status);
    if (ward) params.set("ward", ward);
    if (debounced) params.set("q", debounced);
    api
      .get<Page<PatientSummary>>(`/patients?${params.toString()}`)
      .then((p) => setPage(p))
      .catch(() => undefined);
  }, [status, ward, debounced, current]);

  useEffect(() => {
    api
      .get<Page<Alert>>("/alerts?page_size=100&status=open")
      .then((p) => {
        const map: Record<number, Alert[]> = {};
        for (const a of p.items) {
          (map[a.patient_id] ??= []).push(a);
        }
        setAlerts(map);
      })
      .catch(() => undefined);
  }, []);

  return (
    <div className="page">
      <div className="toolbar">
        <div className="toolbar-left">
          <input className="search" placeholder="Search MRN, name, ward…" value={q} onChange={(e) => { setQ(e.target.value); setCurrent(1); }} />
          <select value={status} onChange={(e) => { setStatus(e.target.value); setCurrent(1); }}>
            <option value="">All statuses</option>
            {STATUSES.map((s) => <option key={s} value={s}>{s.replace("_", " ")}</option>)}
          </select>
          <select value={ward} onChange={(e) => { setWard(e.target.value); setCurrent(1); }}>
            <option value="">All wards</option>
            {WARDS.map((w) => <option key={w} value={w}>{w}</option>)}
          </select>
        </div>
        <span className="muted">{page?.total ?? "…"} patients</span>
      </div>

      {!page ? (
        <Spinner label="Loading patients…" />
      ) : page.items.length === 0 ? (
        <Card><EmptyState title="No patients match" hint="Adjust filters or search term." /></Card>
      ) : (
        <Card className="no-pad">
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Patient</th>
                  <th>MRN</th>
                  <th>Ward / Bed</th>
                  <th>Risk</th>
                  <th>Status</th>
                  <th>Open Alerts</th>
                  <th>Admitted</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {page.items.map((p) => {
                  const open = alerts[p.id] ?? [];
                  return (
                    <tr key={p.id} className={cn(p.status === "critical" && "row-critical")}>
                      <td>
                        <div className="cell-user">
                          <div className={cn("avatar", p.status === "critical" && "danger")}>{`${p.first_name[0]}${p.last_name[0]}`}</div>
                          <div>
                            <Link to={`/patients/${p.id}`} className="strong link">{p.first_name} {p.last_name}</Link>
                            <p className="muted xs">{p.gender} · {p.age ?? "?"}y</p>
                          </div>
                        </div>
                      </td>
                      <td className="mono">{p.mrn}</td>
                      <td>{p.ward} · {p.room}-{p.bed}</td>
                      <td>
                        <span className={cn("risk-pill", p.risk_score >= 0.7 ? "hi" : p.risk_score >= 0.4 ? "mid" : "lo")}>
                          {fmtNum(p.risk_score * 100, 0)}
                        </span>
                      </td>
                      <td><StatusBadge value={p.status} /></td>
                      <td>
                        {open.length ? (
                          <Link to={`/patients/${p.id}`} className="alert-count">{open.length} open</Link>
                        ) : (
                          <span className="muted">—</span>
                        )}
                      </td>
                      <td className="muted">{fmtTime(p.admitted_at)}</td>
                      <td><Link className="btn btn-subtle btn-sm" to={`/patients/${p.id}`}>View →</Link></td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <div className="pager">
            <button className="btn btn-ghost btn-sm" disabled={current <= 1} onClick={() => setCurrent((c) => c - 1)}>← Prev</button>
            <span className="muted">Page {page.page} of {page.pages}</span>
            <button className="btn btn-ghost btn-sm" disabled={current >= page.pages} onClick={() => setCurrent((c) => c + 1)}>Next →</button>
          </div>
        </Card>
      )}
    </div>
  );
}
