import { useEffect, useState } from "react";
import { Card, CardHeader, Spinner } from "../components/ui";
import { api } from "../lib/api";
import type { SystemSettings } from "../lib/types";

const STRATEGIES = ["summary_only", "full", "hybrid"];

export function Settings() {
  const [settings, setSettings] = useState<SystemSettings | null>(null);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    api.get<SystemSettings>("/settings").then(setSettings).catch(() => undefined);
  }, []);

  const update = <K extends keyof SystemSettings>(key: K, value: SystemSettings[K]) => {
    setSettings((s) => (s ? { ...s, [key]: value } : s));
    setSaved(false);
  };

  const save = async () => {
    if (!settings) return;
    try {
      const res = await api.patch<SystemSettings>("/settings", settings);
      setSettings(res);
      setSaved(true);
      setTimeout(() => setSaved(false), 2500);
    } catch {
      /* ignore */
    }
  };

  if (!settings) return <div className="page"><Spinner label="Loading settings…" /></div>;

  return (
    <div className="page">
      <Card>
        <CardHeader
          title="System Settings"
          subtitle="Edge inference and alerting policies"
          action={<button className="btn btn-primary" onClick={save}>Save changes</button>}
        />
        {saved ? <div className="toast">Settings saved ✓</div> : null}
        <div className="settings-grid">
          <label className="toggle-row">
            <div>
              <strong>Auto-escalation</strong>
              <p className="muted xs">Escalate unacknowledged alerts automatically</p>
            </div>
            <input type="checkbox" checked={settings.alert_auto_escalation} onChange={(e) => update("alert_auto_escalation", e.target.checked)} />
          </label>

          <label className="toggle-row">
            <div>
              <strong>MQTT bridge</strong>
              <p className="muted xs">Ingest vitals from the IoT gateway</p>
            </div>
            <input type="checkbox" checked={settings.mqtt_enabled} onChange={(e) => update("mqtt_enabled", e.target.checked)} />
          </label>

          <label className="toggle-row">
            <div>
              <strong>Bandwidth save mode</strong>
              <p className="muted xs">Send summaries to the cloud instead of full telemetry</p>
            </div>
            <input type="checkbox" checked={settings.bandwidth_save_mode} onChange={(e) => update("bandwidth_save_mode", e.target.checked)} />
          </label>

          <label className="toggle-row">
            <div>
              <strong>Twilio SMS alerts</strong>
              <p className="muted xs">Send SMS for alerts above threshold</p>
            </div>
            <input type="checkbox" checked={settings.twilio_enabled} onChange={(e) => update("twilio_enabled", e.target.checked)} />
          </label>

          <div className="field">
            <span>Escalation after (minutes)</span>
            <input type="number" min={1} value={settings.escalation_after_minutes} onChange={(e) => update("escalation_after_minutes", Number(e.target.value))} />
          </div>

          <div className="field">
            <span>Critical alert TTL (minutes)</span>
            <input type="number" min={1} value={settings.critical_alert_ttl_minutes} onChange={(e) => update("critical_alert_ttl_minutes", Number(e.target.value))} />
          </div>

          <div className="field">
            <span>Telemetry interval (s)</span>
            <input type="number" min={1} value={settings.telemetry_interval_s} onChange={(e) => update("telemetry_interval_s", Number(e.target.value))} />
          </div>

          <div className="field">
            <span>Confidence threshold</span>
            <input
              type="number"
              min={0.5}
              max={0.99}
              step={0.01}
              value={settings.inference_confidence_threshold}
              onChange={(e) => update("inference_confidence_threshold", Number(e.target.value))}
            />
          </div>

          <div className="field">
            <span>Edge upload strategy</span>
            <select value={settings.edge_upload_strategy} onChange={(e) => update("edge_upload_strategy", e.target.value)}>
              {STRATEGIES.map((s) => <option key={s} value={s}>{s.replace("_", " ")}</option>)}
            </select>
          </div>

          <div className="field">
            <span>SMS alert threshold</span>
            <select value={settings.sms_alert_threshold} onChange={(e) => update("sms_alert_threshold", e.target.value)}>
              {["critical", "high", "medium"].map((s) => <option key={s} value={s}>{s}</option>)}
            </select>
          </div>

          <div className="field">
            <span>Email alert threshold</span>
            <select value={settings.email_alert_threshold} onChange={(e) => update("email_alert_threshold", e.target.value)}>
              {["critical", "high", "medium", "low"].map((s) => <option key={s} value={s}>{s}</option>)}
            </select>
          </div>

          <div className="field">
            <span>Vitals retention (days)</span>
            <input type="number" min={7} value={settings.retention_days_vitals} onChange={(e) => update("retention_days_vitals", Number(e.target.value))} />
          </div>

          <div className="field">
            <span>Alert retention (days)</span>
            <input type="number" min={7} value={settings.retention_days_alerts} onChange={(e) => update("retention_days_alerts", Number(e.target.value))} />
          </div>
        </div>
      </Card>
    </div>
  );
}
