import { create } from "zustand";
import type { User } from "../types/auth";

interface AuthState {
  accessToken: string | null;
  refreshToken: string | null;
  user: User | null;
  isAuthenticated: boolean;
  setTokens: (accessToken: string, refreshToken: string) => void;
  setAccessToken: (accessToken: string) => void;
  setUser: (user: User) => void;
  logout: () => void;
}

const ACCESS_TOKEN_KEY = "examsphere.access_token";
const REFRESH_TOKEN_KEY = "examsphere.refresh_token";

export const useAuthStore = create<AuthState>((set) => ({
  accessToken: sessionStorage.getItem(ACCESS_TOKEN_KEY),
  refreshToken: sessionStorage.getItem(REFRESH_TOKEN_KEY),
  user: null,
  isAuthenticated: Boolean(sessionStorage.getItem(ACCESS_TOKEN_KEY)),

  setTokens: (accessToken, refreshToken) => {
    sessionStorage.setItem(ACCESS_TOKEN_KEY, accessToken);
    sessionStorage.setItem(REFRESH_TOKEN_KEY, refreshToken);
    set({ accessToken, refreshToken, isAuthenticated: true });
  },

  setAccessToken: (accessToken) => {
    sessionStorage.setItem(ACCESS_TOKEN_KEY, accessToken);
    set({ accessToken });
  },

  setUser: (user) => set({ user }),

  logout: () => {
    sessionStorage.removeItem(ACCESS_TOKEN_KEY);
    sessionStorage.removeItem(REFRESH_TOKEN_KEY);
    set({ accessToken: null, refreshToken: null, user: null, isAuthenticated: false });
  },
}));
