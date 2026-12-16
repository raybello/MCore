import type { NextConfig } from "next";

// SW-UI-R33: one static export for the web build (served by SW-ORC --ui-dir) and the Electron shell (app:// protocol).
const config: NextConfig = {
  output: "export",
  trailingSlash: false,
  images: { unoptimized: true },
  reactStrictMode: true,
  poweredByHeader: false,
  productionBrowserSourceMaps: false,
  eslint: { ignoreDuringBuilds: true }, // lint runs as its own CI step (pnpm lint)
  typescript: { ignoreBuildErrors: false },
};

export default config;
