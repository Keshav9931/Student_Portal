/**
 * Central auth state: tokens, current user, and the actions that mutate them.
 * Wrap the app root with <AuthProvider> (done in app/_layout.tsx).
 */
import React, { createContext, useContext, useEffect, useMemo, useState } from "react";
import { ACCESS_TOKEN_KEY, REFRESH_TOKEN_KEY } from "@/api/client";
import { authApi } from "@/api/authApi";
import { getItem, removeItem, setItem } from "@/utils/storage";

interface User {
  id: string;
  full_name: string;
  email: string;
  roles: string;
  is_verified: boolean;
  is_active: boolean;
  totp_enabled: boolean;
}

interface AuthContextValue {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  loginWithTokens: (accessToken: string, refreshToken: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshCurrentUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const refreshCurrentUser = async () => {
    try {
      const { data } = await authApi.me();
      setUser(data);
    } catch {
      setUser(null);
    }
  };

  const loginWithTokens = async (accessToken: string, refreshToken: string) => {
    await setItem(ACCESS_TOKEN_KEY, accessToken);
    await setItem(REFRESH_TOKEN_KEY, refreshToken);
    await refreshCurrentUser();
  };

  const logout = async () => {
    const refreshToken = await getItem(REFRESH_TOKEN_KEY);
    try {
      if (refreshToken) await authApi.logout(refreshToken);
    } catch {
      // Even if the network call fails, clear local state so the user is
      // logged out on this device.
    }
    await removeItem(ACCESS_TOKEN_KEY);
    await removeItem(REFRESH_TOKEN_KEY);
    setUser(null);
  };

  useEffect(() => {
    (async () => {
      const accessToken = await getItem(ACCESS_TOKEN_KEY);
      if (accessToken) {
        await refreshCurrentUser();
      }
      setIsLoading(false);
    })();
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      isAuthenticated: !!user,
      isLoading,
      loginWithTokens,
      logout,
      refreshCurrentUser,
    }),
    [user, isLoading]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within an AuthProvider");
  return ctx;
}
