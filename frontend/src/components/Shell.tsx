import { useCallback, useEffect, useState } from "react";
import type { ReactNode } from "react";
import { NavLink, Navigate, Outlet, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../lib/auth";
import { api } from "../lib/api";
import { cn, initials, timeAgo } from "../lib/format";
import type { Notification, WsMessage } from "../lib/types";
import { useRealtime } from "../lib/useRealtime";

const NAV = [
  { to: "/", label: "Dashboard", icon: "▦", end: true },
  { to: "/patients", label: "Patients", icon: "◉" },
  { to: "/alerts", label: "Alerts", icon: "⚠", badge: true },
  { to: "/devices", label: "Devices", icon: "◈" },
  { to: "/models", label: "ML Models", icon: "◍" },
  { to: "/analytics", label: "Analytics", icon: "◔" },
  { to: "/simulation", label: "Simulation Lab", icon: "⟁" },
  { to: "/settings", label: "Settings", icon: "⚙" },
];

function NotificationBell({
  items,
  onMarkAllRead,
}: {
  items: Notification[];
  onMarkAllRead: () => void;
}) {
  const [open, setOpen] = useState(false);
  const unread = items.filter((n) => !n.read).length;

  return (
    <div className="notif-wrap">
      <button className={cn("icon-btn", open && "active")} onClick={() => setOpen((v) => !v)} title="Notifications">
        <span className="bell">🔔</span>
        {unread > 0 ? <span className="notif-count">{unread}</span> : null}
      </button>
      {open ? (
        <div className="notif-panel">
          <div className="notif-head">
            <strong>Notifications</strong>
            <button className="link-btn" onClick={onMarkAllRead}>
              Mark all read
            </button>
          </div>
          <div className="notif-list">
            {items.length === 0 ? <p className="notif-empty">No notifications</p> : null}
            {items.map((n) => (
              <div key={n.id} className={cn("notif-item", !n.read && "unread")}>
                <div className="notif-title">
                  <span className={cn("notif-dot", `lv-${n.level}`)} />
                  <strong>{n.title}</strong>
                  <time>{timeAgo(n.created_at)}</time>
                </div>
                <p>{n.message}</p>
              </div>
            ))}
          </div>
        </div>
      ) : null}
    </div>
  );
}

function Sidebar({ alertCount }: { alertCount: number }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  return (
    <aside className="sidebar">
      <div className="brand">
        <div className="brand-mark">
          <svg viewBox="0 0 32 32" width="26" height="26">
            <path d="M4 16h6l2.5-6 4 12 3-8 2 2h6.5" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </div>
        <div className="brand-text">
          <strong>EdgeCare</strong>
          <span>IoT Platform</span>
        </div>
      </div>

      <nav className="nav">
        {NAV.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.end}
            className={({ isActive }) => cn("nav-item", isActive && "active")}
          >
            <span className="nav-icon">{item.icon}</span>
            <span className="nav-label">{item.label}</span>
            {item.badge && alertCount > 0 ? <span className="nav-badge">{alertCount > 99 ? "99+" : alertCount}</span> : null}
          </NavLink>
        ))}
      </nav>

      <div className="sidebar-foot">
        <div className="user-chip">
          <div className="avatar">{user ? initials(user.full_name) : "?"}</div>
          <div className="user-meta">
            <strong>{user?.full_name}</strong>
            <span>{user?.role.replace("_", " ")}</span>
          </div>
          <button className="icon-btn" title="Log out" onClick={() => { logout(); navigate("/login"); }}>
            ⎋
          </button>
        </div>
      </div>
    </aside>
  );
}

export function Shell() {
  const { user, loading } = useAuth();
  const location = useLocation();
  const [alertCount, setAlertCount] = useState(0);
  const [notifications, setNotifications] = useState<Notification[]>([]);

  const loadNotifications = useCallback(async () => {
    try {
      const page = await api.get<{ items: Notification[]; total: number }>("/notifications?page_size=8");
      setNotifications(page.items);
    } catch {
      /* ignore */
    }
  }, []);

  useEffect(() => {
    void loadNotifications();
    api
      .get<{ items: { status: string }[]; total: number }>("/alerts?status=open&page_size=1")
      .then((page) => setAlertCount(page.total))
      .catch(() => undefined);
  }, [loadNotifications]);

  // Single shared subscription; every page receives the same stream.
  const wsConnected = useRealtime(["vitals", "alerts", "devices", "inference", "notifications", "system"], (msg: WsMessage) => {
    if (msg.event === "alert_created") setAlertCount((c) => c + 1);
    if (msg.event === "notification") void loadNotifications();
  });

  const markAllRead = async () => {
    try {
      await api.post("/notifications/read-all");
      await loadNotifications();
    } catch {
      /* ignore */
    }
  };

  if (loading) {
    return (
      <div className="boot-screen">
        <div className="spinner" />
        <p>Connecting to EdgeCare…</p>
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace state={{ from: location }} />;

  return (
    <div className="shell">
      <Sidebar alertCount={alertCount} />
      <div className="main">
        <header className="topbar">
          <div className="topbar-left">
            <h1 className="page-title">EdgeCare Command Center</h1>
          </div>
          <div className="topbar-right">
            <span className={cn("rt-indicator", wsConnected && "live")}>
              <span className="pulse-dot" />
              {wsConnected ? "Live stream" : "Reconnecting…"}
            </span>
            <NotificationBell items={notifications} onMarkAllRead={markAllRead} />
            <div className="avatar avatar-sm">{user ? initials(user.full_name) : "?"}</div>
          </div>
        </header>
        <main className="content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}

export function RequirePermission({ perm, children }: { perm: string; children: ReactNode }) {
  const { hasPermission } = useAuth();
  if (!hasPermission(perm)) {
    return (
      <div className="empty">
        <div className="empty-icon">⊘</div>
        <p className="empty-title">Access restricted</p>
        <p className="empty-hint">Your role does not include the "{perm}" permission.</p>
      </div>
    );
  }
  return <>{children}</>;
}
