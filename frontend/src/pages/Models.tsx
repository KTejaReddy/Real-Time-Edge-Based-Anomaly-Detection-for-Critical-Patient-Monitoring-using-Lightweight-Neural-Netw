import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Card, CardHeader, EmptyState, Spinner, StatusBadge } from "../components/ui";
import { api } from "../lib/api";
import { ARCH_LABELS, fmtNum, formatBytes } from "../lib/format";
import type { EdgeModel, Page } from "../lib/types";

export function Models() {
  const [page, setPage] = useState<Page<EdgeModel> | null>(null);
  const [busy, setBusy] = useState<number | null>(null);
  const [notice, setNotice] = useState("");

  const load = async () => {
    const res = await api.get<Page<EdgeModel>>("/models?page_size=100");
    setPage(res);
  };

  useEffect(() => {
    void load().catch(() => undefined);
  }, []);

  const deploy = async (model: EdgeModel) => {
    setBusy(model.id);
    setNotice("");
    try {
      const res = await api.post<{ id: number; name: string; version: string; devices: number }>(
        `/models/${model.id}/deploy`,
        { device_ids: [] },
      );
      setNotice(`${model.name} v${model.version} deployed to ${res.devices ?? 0} device(s).`);
      await load();
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "Deploy failed");
    } finally {
      setBusy(null);
    }
  };

  const chartData = (page?.items ?? []).map((m) => ({
    name: m.name.split(" ")[0],
    accuracy: m.accuracy,
    precision: m.precision,
    recall: m.recall,
    latency: m.latency_ms,
  }));

  return (
    <div className="page">
      {notice ? <div className="toast">{notice}</div> : null}

      {!page ? (
        <Spinner label="Loading models…" />
      ) : page.items.length === 0 ? (
        <Card><EmptyState title="No models registered" hint="Train models in the ml/ package and register them here." /></Card>
      ) : (
        <>
          <Card>
            <CardHeader title="Model Benchmark" subtitle="Accuracy vs. resource footprint" />
            <div className="chart">
              <ResponsiveContainer width="100%" height={280}>
                <BarChart data={chartData} margin={{ top: 8, right: 8, left: -18, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                  <XAxis dataKey="name" stroke="#475569" fontSize={11} tickLine={false} />
                  <YAxis domain={[0, 100]} stroke="#475569" fontSize={11} tickLine={false} />
                  <Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #1e293b", borderRadius: 10, fontSize: 12 }} />
                  <Bar dataKey="accuracy" fill="#22d3ee" radius={[4, 4, 0, 0]} name="Accuracy %" />
                  <Bar dataKey="precision" fill="#a78bfa" radius={[4, 4, 0, 0]} name="Precision %" />
                  <Bar dataKey="recall" fill="#34d399" radius={[4, 4, 0, 0]} name="Recall %" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>

          <div className="model-grid">
            {page.items.map((m) => (
              <Card key={m.id} className="model-card">
                <div className="model-head">
                  <div className="model-icon">{m.architecture === "tiny_lstm" ? "◠" : m.architecture === "autoencoder" ? "⧉" : m.architecture === "isolation_forest" ? "⛃" : "◍"}</div>
                  <div className="model-title">
                    <strong>{m.name}</strong>
                    <p className="muted xs">{ARCH_LABELS[m.architecture] ?? m.architecture} · v{m.version} · {m.framework}</p>
                  </div>
                  <StatusBadge value={m.status} />
                </div>
                <div className="model-metrics">
                  <div><span>Accuracy</span><strong>{fmtNum(m.accuracy, 1)}%</strong></div>
                  <div><span>F1</span><strong>{fmtNum(m.f1_score, 2)}</strong></div>
                  <div><span>ROC-AUC</span><strong>{fmtNum(m.roc_auc, 2)}</strong></div>
                  <div><span>Latency</span><strong>{fmtNum(m.latency_ms, 1)} ms</strong></div>
                  <div><span>Size</span><strong>{formatBytes(m.size_kb)}</strong></div>
                  <div><span>Params</span><strong>{fmtNum(m.params_millions, 2)} M</strong></div>
                  <div><span>Power</span><strong>{fmtNum(m.power_mw, 0)} mW</strong></div>
                  <div><span>Memory</span><strong>{formatBytes(m.memory_kb)}</strong></div>
                </div>
                <div className="model-foot">
                  <span className="muted xs">
                    {m.status === "deployed"
                      ? `Deployed on ${m.deployed_device_count} device${m.deployed_device_count === 1 ? "" : "s"}`
                      : "Not deployed"}
                  </span>
                  <button className="btn btn-primary btn-sm" disabled={busy === m.id || m.status === "deployed"} onClick={() => deploy(m)}>
                    {busy === m.id ? "Deploying…" : m.status === "deployed" ? "Deployed ✓" : "Deploy to edge"}
                  </button>
                </div>
              </Card>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
