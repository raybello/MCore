import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import { tokensCss } from "@/lib/tokens";
import "@xyflow/react/dist/style.css";
import "./globals.css";

export const metadata: Metadata = {
  title: "MCore Cell",
  description: "MCore operator app (SW-UI): cell twin, guided and advanced operation, sequences",
};

export const viewport: Viewport = { width: "device-width", initialScale: 1 };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" data-theme="light">
      <head>
        <style id="mcore-tokens">{tokensCss()}</style>
      </head>
      <body>{children}</body>
    </html>
  );
}
