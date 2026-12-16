import type { ChildProcess } from "node:child_process";
import { startCell, stopCell } from "./orc-server";

export default async function globalSetup(): Promise<() => Promise<void>> {
  const cells: ChildProcess[] = await Promise.all([startCell("web"), startCell("electron")]);
  return async () => {
    await Promise.all(cells.map(stopCell));
  };
}
