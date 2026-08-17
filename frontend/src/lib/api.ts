// Lightweight fetch client with JWT auth, auto-refresh, and typed responses.
import type { TokenResponse } from "./types";

const API_BASE = "/api/v1";
const STORAGE_KEYS = { access: "edgecare.access", refresh: "edgecare.refresh", user: "edgecare.user" };

export class ApiError extends Error {
  status: number;
  detail: string;
  constructor(status: number, detail: string) {
    super(detail);
    this.status = status;
    this.detail = detail;
  }
}

let accessToken = localStorage.getItem(STORAGE_KEYS.access) || "";
let refreshPromise: Promise<string> | null = null;

// Fired whenever the session is cleared because it expired or became invalid.
// The AuthProvider subscribes so it can reset its React state and bounce the
// user to the login page instead of leaving the UI firing repeated 401s.
type ExpiryListener = () => void;
const expiryListeners = new Set<ExpiryListener>();

function notifyExpiry() {
  for (const fn of expiryListeners) fn();
}

export const auth = {
  get token() {
    return accessToken;
  },
  setTokens(access: string, refresh: string) {
    accessToken = access;
    localStorage.setItem(STORAGE_KEYS.access, access);
    localStorage.setItem(STORAGE_KEYS.refresh, refresh);
  },
  setUser(user: unknown) {
    localStorage.setItem(STORAGE_KEYS.user, JSON.stringify(user));
  },
  getUser<T>() {
    try {
      return JSON.parse(localStorage.getItem(STORAGE_KEYS.user) || "null") as T | null;
    } catch {
      return null;
    }
  },
  onExpiry(fn: ExpiryListener): () => void {
    expiryListeners.add(fn);
    return () => expiryListeners.delete(fn);
  },
  clear() {
    accessToken = "";
    localStorage.removeItem(STORAGE_KEYS.access);
    localStorage.removeItem(STORAGE_KEYS.refresh);
    localStorage.removeItem(STORAGE_KEYS.user);
    notifyExpiry();
  },
  get refreshToken() {
    return localStorage.getItem(STORAGE_KEYS.refresh) || "";
  },
};

async function refreshAccessToken(): Promise<string> {
  if (!refreshPromise) {
    refreshPromise = (async () => {
      const res = await fetch(`${API_BASE}/auth/refresh`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: auth.refreshToken }),
      });
      if (!res.ok) throw new ApiError(res.status, "Session expired");
      const data = (await res.json()) as TokenResponse;
      auth.setTokens(data.access_token, data.refresh_token);
      auth.setUser(data.user);
      return data.access_token;
    })().finally(() => {
      refreshPromise = null;
    });
  }
  return refreshPromise;
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const url = path.startsWith("http") ? path : `${API_BASE}${path}`;
  const headers: Record<string, string> = { ...(options.headers as Record<string, string>) };
  if (options.body && !(options.body instanceof FormData)) headers["Content-Type"] = "application/json";
  if (accessToken) headers["Authorization"] = `Bearer ${accessToken}`;

  let res = await fetch(url, { ...options, headers });
  if (res.status === 401 && auth.refreshToken && !options._retry) {
    const newToken = await refreshAccessToken().catch(() => null);
    if (newToken) {
      headers["Authorization"] = `Bearer ${newToken}`;
      res = await fetch(url, { ...options, headers, _retry: true });
    }
  }
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail ?? body);
    } catch {
      /* keep statusText */
    }
    if (res.status === 401) auth.clear();
    throw new ApiError(res.status, detail);
  }
  return (await res.json()) as T;
}

export const api = {
  get: <T>(path: string) => request<T>(path),
  post: <T>(path: string, body?: unknown) =>
    request<T>(path, { method: "POST", body: body === undefined ? undefined : JSON.stringify(body) }),
  patch: <T>(path: string, body?: unknown) =>
    request<T>(path, { method: "PATCH", body: body === undefined ? undefined : JSON.stringify(body) }),
  put: <T>(path: string, body?: unknown) =>
    request<T>(path, { method: "PUT", body: body === undefined ? undefined : JSON.stringify(body) }),
  delete: <T>(path: string) => request<T>(path, { method: "DELETE" }),
};

declare global {
  // eslint-disable-next-line @typescript-eslint/consistent-type-definitions
  interface RequestInit {
    _retry?: boolean;
  }
}
