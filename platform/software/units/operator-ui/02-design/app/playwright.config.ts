import { defineConfig } from "@playwright/test";

// SW-UI-R14, R33: the main flows on the web build (headless Chromium, served by the SW-ORC simulator) and on the
// Electron build, each against its own simulated cell. Build first: `pnpm build`.
export default defineConfig({
  testDir: "e2e",
  globalSetup: "./e2e/global-setup.ts",
  fullyParallel: false,
  workers: 2,
  timeout: 1_500_000, // a dry run checks every hand-off and transit against the fixed structure too (SW-ORC-R38): ~270 s for e2e-smoke on a loaded workstation
  expect: { timeout: 60_000 }, // dry runs plan transits cold on the simulator (self-collision included, SW-ORC-R37)
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [["list"], ["html", { open: "never" }]] : "list",
  use: { trace: "retain-on-failure", screenshot: "only-on-failure", viewport: { width: 1600, height: 960 } },
  projects: [
    { name: "web", metadata: { cell: "web" }, testIgnore: /(recipes|builder)\.spec\.ts/ },
    { name: "electron", metadata: { cell: "electron" }, testIgnore: /(recipes|builder)\.spec\.ts/ },
    // MCORE-261: e2e-smoke and TV-1 (slot 1, slots 1-2) end to end, each on its own fresh cell, after the flows
    { name: "recipes", metadata: { cell: "web" }, testMatch: /recipes\.spec\.ts/, dependencies: ["web", "electron"] },
    // MCORE-261: the recipe and sequence builder (from scratch, edits, undo, connections, uploads, e2e-smoke rebuilt
    // and run, TV-1 round trip), on its own fresh cell, after the flows
    { name: "builder", metadata: { cell: "web" }, testMatch: /builder\.spec\.ts/, dependencies: ["web", "electron"] },
  ],
});
