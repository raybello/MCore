"use client";
import { useEffect, useState } from "react";
import { useStore } from "zustand";
import { createAppStore, type AppStore } from "@/state/store";
import { browserSocket } from "@/lib/socket";
import { StoreContext, desktop } from "./context";
import { LoginScreen } from "./LoginScreen";
import { Workbench } from "./Workbench";
import type { ThemeName } from "@/lib/tokens";

function initialTheme(): ThemeName {
  try {
    const t = localStorage.getItem("mcore.theme");
    if (t === "light" || t === "dark") return t;
  } catch {
    /* storage unavailable */
  }
  return window.matchMedia?.("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

export function App() {
  const [store, setStore] = useState<AppStore | null>(null);
  const [theme, setTheme] = useState<ThemeName>("light");

  useEffect(() => setTheme(initialTheme()), []);
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem("mcore.theme", theme);
    } catch {
      /* ignore */
    }
  }, [theme]);

  async function connect(origin: string, user: string, password: string): Promise<boolean> {
    const d = desktop();
    if (d) await d.setCell(origin);
    // REST goes to the page's own origin: the cell itself (web build) or app://mcore proxied by Electron (SW-UI-R33)
    const s = createAppStore({ restBase: "", socket: browserSocket }, origin);
    s.actions.setTheme(theme);
    const ok = await s.actions.login(user, password);
    if (ok) {
      setStore(s);
      window.__mcore = { store: s };
    } else {
      const last = s.getState().messages.at(-1);
      throw new Error(last?.text ?? "login failed");
    }
    return ok;
  }

  if (!store) return <LoginScreen onConnect={connect} theme={theme} onTheme={setTheme} />;
  return (
    <StoreContext.Provider value={store}>
      <Bound store={store} onTheme={setTheme} onLogout={() => setStore(null)} />
    </StoreContext.Provider>
  );
}

function Bound({ store, onTheme, onLogout }: { store: AppStore; onTheme: (t: ThemeName) => void; onLogout: () => void }) {
  const theme = useStore(store, (s) => s.theme);
  const token = useStore(store, (s) => s.token);
  useEffect(() => onTheme(theme), [theme, onTheme]);
  useEffect(() => {
    if (token === null) onLogout();
  }, [token, onLogout]);
  useEffect(() => {
    const bye = () => void store.actions.logout();
    window.addEventListener("beforeunload", bye);
    return () => window.removeEventListener("beforeunload", bye);
  }, [store]);
  return <Workbench />;
}
