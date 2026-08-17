import type { CSSProperties, ReactNode } from "react";
import { cn, SEVERITY_COLORS, STATUS_COLORS } from "../lib/format";

export function Card({ className, children, style }: { className?: string; children: ReactNode; style?: CSSProperties }) {
  return (
    <div className={cn("card", className)} style={style}>
      {children}
    </div>
  );
}

export function CardHeader({ title, subtitle, action }: { title: ReactNode; subtitle?: ReactNode; action?: ReactNode }) {
  return (
    <div className="card-header">
      <div>
        <h3 className="card-title">{title}</h3>
        {subtitle ? <p className="card-subtitle">{subtitle}</p> : null}
      </div>
      {action ? <div className="card-action">{action}</div> : null}
    </div>
  );
}

export function Badge({ color, children, className }: { color?: string; children: ReactNode; className?: string }) {
  return (
    <span className={cn("badge", className)} style={color ? { "--badge-color": color } as CSSProperties : undefined}>
      {children}
    </span>
  );
}

export function StatusBadge({ value, children }: { value: string; children?: ReactNode }) {
  const color = STATUS_COLORS[value] ?? "#94a3b8";
  return <Badge color={color}>{children ?? value.replaceAll("_", " ")}</Badge>;
}

export function SeverityBadge({ value }: { value: string }) {
  const color = SEVERITY_COLORS[value] ?? "#94a3b8";
  return (
    <span className="sev-badge" style={{ "--sev-color": color } as CSSProperties}>
      <span className="dot" />
      {value.toUpperCase()}
    </span>
  );
}

export function Pill({ children, tone = "default" }: { children: ReactNode; tone?: "default" | "accent" | "warn" | "danger" | "success" }) {
  return <span className={cn("pill", `pill-${tone}`)}>{children}</span>;
}

export function Button({
  children,
  onClick,
  variant = "primary",
  size = "md",
  disabled,
  type = "button",
  className,
  title,
}: {
  children: ReactNode;
  onClick?: () => void;
  variant?: "primary" | "ghost" | "danger" | "subtle";
  size?: "sm" | "md";
  disabled?: boolean;
  type?: "button" | "submit";
  className?: string;
  title?: string;
}) {
  return (
    <button
      type={type}
      title={title}
      className={cn("btn", `btn-${variant}`, `btn-${size}`, className)}
      onClick={onClick}
      disabled={disabled}
    >
      {children}
    </button>
  );
}

export function Spinner({ label = "Loading…" }: { label?: string }) {
  return (
    <div className="spinner-wrap">
      <div className="spinner" />
      <span>{label}</span>
    </div>
  );
}

export function EmptyState({ icon = "◎", title, hint }: { icon?: string; title: string; hint?: string }) {
  return (
    <div className="empty">
      <div className="empty-icon">{icon}</div>
      <p className="empty-title">{title}</p>
      {hint ? <p className="empty-hint">{hint}</p> : null}
    </div>
  );
}

export function Stat({ label, value, unit, sub, tone }: { label: string; value: ReactNode; unit?: string; sub?: ReactNode; tone?: string }) {
  return (
    <div className="stat">
      <p className="stat-label">{label}</p>
      <p className="stat-value">
        {value}
        {unit ? <span className="stat-unit">{unit}</span> : null}
      </p>
      {sub ? <p className="stat-sub" style={tone ? { color: tone } : undefined}>{sub}</p> : null}
    </div>
  );
}

export function Gauge({ value, max = 100, label, color }: { value: number; max?: number; label: string; color?: string }) {
  const p = Math.min(100, Math.max(0, (value / max) * 100));
  return (
    <div className="gauge" style={{ "--gauge-p": `${p}%`, "--gauge-c": color ?? "#22d3ee" } as CSSProperties}>
      <div className="gauge-head">
        <span>{label}</span>
        <strong>{value.toFixed(0)}</strong>
      </div>
      <div className="gauge-track">
        <div className="gauge-fill" />
      </div>
    </div>
  );
}
