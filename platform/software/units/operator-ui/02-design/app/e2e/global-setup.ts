import type { ChildProcess } from "node:child_process";
import { startCell } from "./orc-server";

export default async function globalSetup(): Promise<() => Promise<void>> {
  const cells: ChildProcess[] = await Promise.all([startCell("web"), startCell("electron")]);
  return async () => {
    for (const c of cells) c.kill("SIGTERM");
  };
}
