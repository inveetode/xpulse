import { create } from "zustand";
import { createJSONStorage, persist } from "zustand/middleware";

interface AuthState {
  token: string | null;
  refreshToken: string | null;
  username: string | null;
  setTokens: (access: string, refresh: string, username?: string) => void;
  logout: () => void;
}

// sessionStorage is scoped to the tab and cleared when the browser is closed,
// reducing the window for token theft compared to localStorage.
export const useAuth = create<AuthState>()(
  persist(
    (set) => ({
      token: null,
      refreshToken: null,
      username: null,
      setTokens: (access, refresh, username) =>
        set({ token: access, refreshToken: refresh, username: username ?? null }),
      logout: () => set({ token: null, refreshToken: null, username: null }),
    }),
    {
      name: "xpulse-auth",
      storage: createJSONStorage(() => sessionStorage),
    }
  )
);
