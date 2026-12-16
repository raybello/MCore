// The typed, minimal desktop bridge (SW-UI-R24, R33). Nothing else of Node or Electron reaches the renderer.
import { contextBridge, ipcRenderer } from "electron";

const bridge = {
  platform: process.platform,
  getCell: (): Promise<string> => ipcRenderer.invoke("cell:get") as Promise<string>,
  setCell: (url: string): Promise<void> => ipcRenderer.invoke("cell:set", url) as Promise<void>,
  discover: (): Promise<string[]> => ipcRenderer.invoke("cell:discover") as Promise<string[]>,
  saveText: (name: string, text: string): Promise<boolean> => ipcRenderer.invoke("file:saveText", name, text) as Promise<boolean>,
  printToPdf: (name: string, html: string): Promise<boolean> => ipcRenderer.invoke("file:printPdf", name, html) as Promise<boolean>,
};

contextBridge.exposeInMainWorld("mcoreDesktop", bridge);

export type DesktopBridgeImpl = typeof bridge;
