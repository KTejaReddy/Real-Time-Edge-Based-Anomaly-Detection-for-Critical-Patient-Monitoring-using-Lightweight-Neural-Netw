import { useEffect, useState } from "react";
import { Card, CardHeader, EmptyState, Pill, Spinner, StatusBadge } from "../components/ui";
import { api } from "../lib/api";
import { fmtDateTime } from "../lib/format";
import type { Page, Scenario, SimulationRun, WsMessage } from "../lib/types";
import { useRealtime } from "../lib/useRealtime";

export function Simulation() {
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [runs, setRuns] = useState<Page<SimulationRun> | null>(null);
  const [selected, setSelected] = useState("");
  const [duration, setDuration] = useState(30);
  const [busy, setBusy] = useState(false);

  const load = async () => {
    const [sc, r] = await Promise.all([
      api.get<Scenario[]>("/simulation/scenarios"),
      api.get<Page<SimulationRun>>("/simulation?page_size=20"),
    ]);
    setScenarios(sc);
    setRuns(r);
    if (!selected && sc.length) setSelected(sc[0].key);
  };

  useEffect(() => {
    void load().catch(() => undefined);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Simulation runs are not broadcast; watch for vitals fan-out as a proxy
  // and poll the run list while one is active.
  useRealtime(["vitals", "system"], (msg: WsMessage) => {
    if (msg.event === "vitals_update" || msg.event === "model_deployed") void load().catch(() => undefined);
  });

  // Simulation completion is not broadcast; poll while any run is active.
  const anyRunning = runs?.items.some((r) => r.status === "running");
  useEffect(() => {
    if (!anyRunning) return;
    const t = setInterval(() => void load().catch(() => undefined), 2000);
    return () => clearInterval(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [anyRunning]);

  const createAndRun = async () => {
    if (!selected) return;
    setBusy(true);
    try {
      const run = await api.post<SimulationRun>("/simulation", {
        scenario: selected,
        duration_s: duration,
      });
      await api.post<SimulationRun>(`/simulation/${run.id}/start`);
      await load();
    } catch {
      /* ignore */
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="page">
      <div className="grid-2">
        <Card>
          <CardHeader title="Clinical Scenario Simulator" subtitle="Inject realistic vitals streams to test the full pipeline" />
          <div className="scenario-list">
            {scenarios.map((s) => (
              <button
                key={s.key}
                className={`scenario ${selected === s.key ? "active" : ""}`}
                onClick={() => setSelected(s.key)}
              >
                <div>
                  <strong>{s.name}</strong>
                  <p className="muted xs">{s.description}</p>
                </div>
                {selected === s.key ? <span className="check">✓</span> : null}
              </button>
            ))}
          </div>
          <div className="sim-actions">
            <label className="field inline">
              <span>Duration (s)</span>
              <input
                type="number"
                min={5}
                max={300}
                value={duration}
                onChange={(e) => setDuration(Number(e.target.value) || 30)}
              />
            </label>
            <button className="btn btn-primary btn-lg" disabled={busy || !selected} onClick={createAndRun}>
              {busy ? "Running simulation…" : "▶ Run scenario"}
            </button>
          </div>
        </Card>

        <Card>
          <CardHeader title="Simulation Runs" subtitle="Recent executions" />
          {!runs ? (
            <Spinner label="Loading runs…" />
          ) : runs.items.length === 0 ? (
            <EmptyState title="No runs yet" hint="Pick a scenario and run it to see the pipeline in action." />
          ) : (
            <div className="sim-runs">
              {runs.items.map((r) => (
                <div key={r.id} className="sim-run">
                  <div>
                    <div className="sim-run-head">
                      <strong>{r.name}</strong>
                      <StatusBadge value={r.status} />
                    </div>
                    <p className="muted xs">{r.scenario.replaceAll("_", " ")} · {r.duration_s}s · {fmtDateTime(r.created_at)}</p>
                    {r.result && Object.keys(r.result).length ? (
                      <div className="sim-result">
                        {Object.entries(r.result as Record<string, unknown>).slice(0, 4).map(([k, v]) => (
                          <span key={k}><Pill tone="accent">{k}: {String(v)}</Pill></span>
                        ))}
                      </div>
                    ) : null}
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
