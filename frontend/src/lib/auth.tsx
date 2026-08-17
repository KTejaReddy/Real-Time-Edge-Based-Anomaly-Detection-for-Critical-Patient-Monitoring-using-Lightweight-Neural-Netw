import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { api, auth } from "./api";
import type { TokenResponse, User } from "./types";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  login: (username: string, password: string) => Promise<User>;
  logout: () => void;
  hasPermission: (perm: string) => boolean;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(() => auth.getUser<User>());
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const bootstrap = async () => {
      if (!auth.token) {
        setLoading(false);
        return;
      }
      try {
        const me = await api.get<User>("/auth/me");
        auth.setUser(me);
        setUser(me);
      } catch {
        auth.clear();
        setUser(null);
      } finally {
        setLoading(false);
      }
    };
    void bootstrap();

    // Keep React state in sync when a request elsewhere triggers a session
    // expiry (e.g. a stale token after the backend rotated secrets). Without
    // this the Shell stays mounted and keeps firing 401s instead of sending
    // the user back to the login page.
    const offExpiry = auth.onExpiry(() => {
      setUser(null);
    });
    return () => offExpiry();
  }, []);

  const login = useCallback(async (username: string, password: string) => {
    const data = await api.post<TokenResponse>("/auth/login", { username, password });
    auth.setTokens(data.access_token, data.refresh_token);
    auth.setUser(data.user);
    setUser(data.user);
    return data.user;
  }, []);

  const logout = useCallback(() => {
    auth.clear();
    setUser(null);
  }, []);

  const refreshUser = useCallback(async () => {
    const me = await api.get<User>("/auth/me");
    auth.setUser(me);
    setUser(me);
  }, []);

  const hasPermission = useCallback(
    (perm: string) => !user || user.role === "admin" || (user.permissions ?? []).includes(perm),
    [user],
  );

  const value = useMemo(
    () => ({ user, loading, login, logout, hasPermission, refreshUser }),
    [user, loading, login, logout, hasPermission, refreshUser],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
