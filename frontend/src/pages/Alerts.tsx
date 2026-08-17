import { useEffect, useState } from "react";
import { Card, EmptyState, SeverityBadge, Spinner, StatusBadge } from "../components/ui";
import { api } from "../lib/api";
import { fmtDateTime, fmtNum, timeAgo } from "../lib/format";
import type { Alert, Page } from "../lib/types";
import { useRealtime } from "../lib/useRealtime";

const SEVERITIES = ["critical", "high", "medium", "low"];
const STATUSES = ["open", "acknowledged", "escalated", "resolved"];

export function Alerts() {
  const [page, setPage] = useState<Page<Alert> | null>(null);
  const [severity, setSeverity] = useState("");
  const [status, setStatus] = useState("open");
  const [current, setCurrent] = useState(1);
  const [busyId, setBusyId] = useState<number | null>(null);

  const load = async (p = current, sev = severity, st = status) => {
    const params = new URLSearchParams({ page: String(p), page_size: "25" });
    if (sev) params.set("severity", sev);
    if (st) params.set("status", st);
    const res = await api.get<Page<Alert>>(`/alerts?${params.toString()}`);
    setPage(res);
  };

  useEffect(() => {
    void load(current, severity, status).catch(() => undefined);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [severity, status, current]);

  useRealtime(["alerts"], (msg) => {
    if (msg.event === "alert_created" || msg.event === "alert_updated") {
      void load(current, severity, status).catch(() => undefined);
    }
  });

  const act = async (alert: Alert, action: string, note?: string) => {
    setBusyId(alert.id);
    try {
      await api.post<Alert>(`/alerts/${alert.id}/action`, { action, note });
      await load(current, severity, status);
    } catch {
      /* ignore */
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="page">
      <div className="toolbar">
        <div className="toolbar-left">
          <select value={severity} onChange={(e) => { setSeverity(e.target.value); setCurrent(1); }}>
            <option value="">All severities</option>
            {SEVERITIES.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
          <select value={status} onChange={(e) => { setStatus(e.target.value); setCurrent(1); }}>
            <option value="">All statuses</option>
            {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
        </div>
        <span className="muted">{page?.total ?? "…"} alerts</span>
      </div>

      {!page ? (
        <Spinner label="Loading alerts…" />
      ) : page.items.length === 0 ? (
        <Card><EmptyState title="No alerts" hint="Adjust filters or check back later." /></Card>
      ) : (
        <div className="alert-list">
          {page.items.map((a) => (
            <Card key={a.id} className={a.severity === "critical" && a.status === "open" ? "alert-card critical" : "alert-card"}>
              <div className="alert-row">
                <SeverityBadge value={a.severity} />
                <div className="alert-main">
                  <div className="alert-title">
                    <strong>{a.alert_type.replaceAll("_", " ")}</strong>
                    <StatusBadge value={a.status} />
                    <span className="muted xs">patient #{a.patient_id}</span>
                    <span className="muted xs">· {a.source}</span>
                  </div>
                  <p>{a.message}</p>
                  {a.recommended_action ? (
                    <p className="rec-action">🩺 {a.recommended_action}</p>
                  ) : null}
                  <div className="alert-meta">
                    <span className="muted xs">confidence {fmtNum(a.confidence * 100, 0)}%</span>
                    <span className="muted xs">· risk {(a.risk_score * 100).toFixed(0)}/100</span>
                    <span className="muted xs">· {timeAgo(a.created_at)}</span>
                    {a.escalation_level > 0 ? <span className="muted xs">· escalated ×{a.escalation_level}</span> : null}
                  </div>
                </div>
                <div className="alert-actions">
                  {a.status === "open" ? (
                    <button className="btn btn-primary btn-sm" disabled={busyId === a.id} onClick={() => act(a, "acknowledge")}>
                      Acknowledge
                    </button>
                  ) : null}
                  {a.status !== "resolved" ? (
                    <button className="btn btn-ghost btn-sm" disabled={busyId === a.id} onClick={() => act(a, "escalate")}>
                      Escalate
                    </button>
                  ) : null}
                  {a.status !== "resolved" ? (
                    <button className="btn btn-subtle btn-sm" disabled={busyId === a.id} onClick={() => act(a, "resolve", "Resolved from console")}>
                      Resolve
                    </button>
                  ) : null}
                </div>
              </div>
              {a.events.length > 0 ? (
                <div className="alert-events">
                  {a.events.slice(-3).map((e) => (
                    <span key={e.id} className="muted xs">· {e.action} by {e.actor_name ?? "system"} {fmtDateTime(e.created_at)}</span>
                  ))}
                </div>
              ) : null}
            </Card>
          ))}
        </div>
      )}

      {page && page.pages > 1 ? (
        <div className="pager">
          <button className="btn btn-ghost btn-sm" disabled={current <= 1} onClick={() => setCurrent((c) => c - 1)}>← Prev</button>
          <span className="muted">Page {page.page} of {page.pages}</span>
          <button className="btn btn-ghost btn-sm" disabled={current >= page.pages} onClick={() => setCurrent((c) => c + 1)}>Next →</button>
        </div>
      ) : null}
    </div>
  );
}
