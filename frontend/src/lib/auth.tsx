import React, { createContext, useContext, useEffect, useState } from "react";
import { api } from "./api";

export interface AuthUser {
  id: number;
  email: string;
  full_name: string;
  mobile_number: string;
  preferred_language: "en" | "te";
  state: string;
  district: string;
  is_active: boolean;
  is_verified: boolean;
  roles: string[];
  primary_role: string;
}

interface AuthContextValue {
  user: AuthUser | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<AuthUser>;
  register: (payload: Record<string, unknown>) => Promise<AuthUser>;
  logout: () => Promise<void>;
  refreshProfile: () => Promise<void>;
  hasRole: (...roles: string[]) => boolean;
}

const AuthContext = createContext<AuthContextValue>({
  user: null,
  loading: true,
  login: async () => {
    throw new Error("AuthContext not mounted");
  },
  register: async () => {
    throw new Error("AuthContext not mounted");
  },
  logout: async () => {},
  refreshProfile: async () => {},
  hasRole: () => false,
});

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<AuthUser | null>(() => {
    const raw = localStorage.getItem("agrisense_user");
    return raw ? JSON.parse(raw) : null;
  });
  const [loading, setLoading] = useState<boolean>(true);

  const refreshProfile = async () => {
    const token = localStorage.getItem("agrisense_access");
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const res = await api.get("/core/auth/me/");
      setUser(res.data);
      localStorage.setItem("agrisense_user", JSON.stringify(res.data));
    } catch {
      setUser(null);
      localStorage.removeItem("agrisense_access");
      localStorage.removeItem("agrisense_refresh");
      localStorage.removeItem("agrisense_user");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshProfile();
  }, []);

  const login = async (email: string, password: string): Promise<AuthUser> => {
    const res = await api.post("/core/auth/login/", { email, password });
    localStorage.setItem("agrisense_access", res.data.access);
    localStorage.setItem("agrisense_refresh", res.data.refresh);
    localStorage.setItem("agrisense_user", JSON.stringify(res.data.user));
    setUser(res.data.user);
    return res.data.user;
  };

  const register = async (payload: Record<string, unknown>): Promise<AuthUser> => {
    const res = await api.post("/core/auth/register/", payload);
    localStorage.setItem("agrisense_access", res.data.access);
    localStorage.setItem("agrisense_refresh", res.data.refresh);
    localStorage.setItem("agrisense_user", JSON.stringify(res.data.user));
    setUser(res.data.user);
    return res.data.user;
  };

  const logout = async () => {
    const refresh = localStorage.getItem("agrisense_refresh");
    try {
      await api.post("/core/auth/logout/", { refresh });
    } catch {
      // ignore network error on logout
    }
    localStorage.removeItem("agrisense_access");
    localStorage.removeItem("agrisense_refresh");
    localStorage.removeItem("agrisense_user");
    setUser(null);
  };

  const hasRole = (...roles: string[]) => {
    if (!user) return false;
    if (user.roles?.includes("SUPER_ADMIN")) return true;
    return roles.some((r) => user.roles?.includes(r) || user.primary_role === r);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, refreshProfile, hasRole }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
