import { fileURLToPath } from "node:url";
import { defineConfig } from "vitest/config";

// Unit tests of the app logic (SW-UI-R14, R28). Coverage scope = the logic modules; React components and the three.js
// renderer class are covered by the Playwright e2e flows instead.
export default defineConfig({
  resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
  test: {
    include: ["tests/unit/**/*.test.ts"],
    environment: "node",
    coverage: {
      provider: "v8",
      include: ["src/lib/**/*.ts", "src/state/**/*.ts", "src/twin/math.ts", "electron/protocol.ts"],
      reporter: ["text", "json-summary", "html"],
      thresholds: { lines: 80, statements: 80, functions: 80, branches: 70 },
    },
  },
});
