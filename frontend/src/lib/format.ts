export function cn(...parts: Array<string | false | null | undefined>): string {
  return parts.filter(Boolean).join(" ");
}

export function fmtNum(n: number | null | undefined, digits = 1): string {
  if (n === null || n === undefined || Number.isNaN(n)) return "—";
  return n.toLocaleString(undefined, { maximumFractionDigits: digits });
}

export function fmtTime(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  return d.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

export function fmtDateTime(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  return d.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function timeAgo(iso: string | null | undefined): string {
  if (!iso) return "—";
  const s = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000);
  if (s < 60) return `${Math.floor(s)}s ago`;
  if (s < 3600) return `${Math.floor(s / 60)}m ago`;
  if (s < 86400) return `${Math.floor(s / 3600)}h ago`;
  return `${Math.floor(s / 86400)}d ago`;
}

export function initials(name: string): string {
  return name
    .split(/\s+/)
    .map((p) => p[0] ?? "")
    .slice(0, 2)
    .join("")
    .toUpperCase();
}

export function formatBytes(kb: number): string {
  if (kb >= 1024) return `${fmtNum(kb / 1024, 2)} MB`;
  return `${fmtNum(kb, 0)} KB`;
}

export const SEVERITY_COLORS: Record<string, string> = {
  critical: "#f43f5e",
  high: "#fb923c",
  medium: "#facc15",
  low: "#38bdf8",
};

export const STATUS_COLORS: Record<string, string> = {
  open: "#f43f5e",
  acknowledged: "#fb923c",
  escalated: "#a78bfa",
  resolved: "#34d399",
  closed: "#64748b",
  stable: "#34d399",
  high_risk: "#fb923c",
  critical: "#f43f5e",
  recovering: "#38bdf8",
  discharged: "#64748b",
  online: "#34d399",
  offline: "#64748b",
  degraded: "#facc15",
  active: "#34d399",
  deployed: "#34d399",
  draft: "#94a3b8",
  archived: "#64748b",
  training: "#a78bfa",
  running: "#38bdf8",
  completed: "#34d399",
  failed: "#f43f5e",
};

export const ARCH_LABELS: Record<string, string> = {
  tiny_cnn: "Tiny CNN",
  tiny_lstm: "Tiny LSTM",
  autoencoder: "Autoencoder",
  isolation_forest: "Isolation Forest",
  ensemble: "Ensemble",
};
