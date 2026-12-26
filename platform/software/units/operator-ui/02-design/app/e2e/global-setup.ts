import type { ChildProcess } from "node:child_process";
import { startCell, stopCell } from "./orc-server";

/**
 * The two cells of the web and Electron flows. `MCORE_E2E_CELLS=none` skips them for a local run of only the projects
 * that start their own cell (`--project=recipes --project=builder --no-deps`): two fewer simulators on the workstation.
 */
export default async function globalSetup(): Promise<() => Promise<void>> {
  if (process.env.MCORE_E2E_CELLS === "none") return async () => undefined;
  const cells: ChildProcess[] = await Promise.all([startCell("web"), startCell("electron")]);
  return async () => {
    await Promise.all(cells.map(stopCell));
  };
}
