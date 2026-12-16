"use client";
import { createContext, useContext } from "react";
import { useStore } from "zustand";
import type { AppState, AppStore } from "@/state/store";

export const StoreContext = createContext<AppStore | null>(null);

export function useAppStore(): AppStore {
  const s = useContext(StoreContext);
  if (!s) throw new Error("StoreContext missing");
  return s;
}

export function useApp<T>(sel: (s: AppState) => T): T {
  return useStore(useAppStore(), sel);
}

export function useActions(): AppStore["actions"] {
  return useAppStore().actions;
}

/** The typed desktop bridge from electron/preload.ts; absent in the web build. */
export interface DesktopBridge {
  platform: string;
  getCell(): Promise<string>;
  setCell(url: string): Promise<void>;
  discover(): Promise<string[]>;
  saveText(name: string, text: string): Promise<boolean>;
  printToPdf(name: string, html: string): Promise<boolean>;
}

declare global {
  interface Window {
    mcoreDesktop?: DesktopBridge;
    __mcore?: Record<string, unknown>;
  }
}

export function desktop(): DesktopBridge | undefined {
  return typeof window !== "undefined" ? window.mcoreDesktop : undefined;
}
