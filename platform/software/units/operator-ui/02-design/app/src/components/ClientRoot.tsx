"use client";
import dynamic from "next/dynamic";

// three.js, WebSockets and React Flow are browser-only: the app mounts on the client (static export, SW-UI-R33).
const App = dynamic(() => import("./App").then((m) => m.App), {
  ssr: false,
  loading: () => <div className="login muted">Loading MCore Cell</div>,
});

export function ClientRoot() {
  return <App />;
}
