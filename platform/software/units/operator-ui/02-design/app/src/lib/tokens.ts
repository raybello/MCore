// The one token set (SW-UI-R10, R17): colours for the light and dark themes, spacing, radii, type scale and motion.
// Flat colours only: no gradients anywhere (the generated CSS and a unit test check it). Status colours are the same
// meaning in the 3D view, the activities tree, the panels and the player: red = collision / contact / refused,
// amber = below a rule, green = ok, blue = active / selected.

export type ThemeName = "light" | "dark";

export interface ColorTokens {
  bg: string; // app background
  surface: string; // panels
  surface2: string; // panel headers, table stripes, inputs
  surface3: string; // hover
  border: string;
  borderStrong: string;
  text: string;
  textMuted: string;
  accent: string; // active / selected / primary action
  accentText: string; // text on accent
  accentSoft: string; // selected row background
  ok: string;
  amber: string;
  red: string;
  okSoft: string;
  amberSoft: string;
  redSoft: string;
  viewport: string; // 3D background
  grid: string;
  part: string; // neutral CAD part
  partAlt: string; // second neutral (station bodies)
  arm: string;
  stale: string;
}

export const COLORS: Record<ThemeName, ColorTokens> = {
  light: {
    bg: "#EEF1F4",
    surface: "#FFFFFF",
    surface2: "#F5F7F9",
    surface3: "#E8ECF0",
    border: "#D3D9E0",
    borderStrong: "#7D8894",
    text: "#141A21",
    textMuted: "#4F5B67",
    accent: "#1B5EAB",
    accentText: "#FFFFFF",
    accentSoft: "#DCE8F6",
    ok: "#1B7A42",
    amber: "#8F5200",
    red: "#B8241B",
    okSoft: "#DFF1E6",
    amberSoft: "#FBEBD2",
    redSoft: "#F9DEDB",
    viewport: "#E4E8EC",
    grid: "#C8CFD6",
    part: "#B9C1C9",
    partAlt: "#9AA5B0",
    arm: "#3E6E9E",
    stale: "#6B7580",
  },
  dark: {
    bg: "#0E1217",
    surface: "#161B21",
    surface2: "#1D232A",
    surface3: "#262E37",
    border: "#2C3540",
    borderStrong: "#6C7988",
    text: "#E5E9ED",
    textMuted: "#A0ABB6",
    accent: "#5A9AE6",
    accentText: "#0B1016",
    accentSoft: "#172A42",
    ok: "#4CC27A",
    amber: "#F0A830",
    red: "#F2675E",
    okSoft: "#16301F",
    amberSoft: "#3A2A10",
    redSoft: "#3D1A18",
    viewport: "#12171D",
    grid: "#26303A",
    part: "#5C6773",
    partAlt: "#47525D",
    arm: "#6E9CCB",
    stale: "#8A949E",
  },
};

/** 3D status fills: the same hue family as the text tokens, brighter so a highlighted part reads on any part grey. */
export const STATUS_3D: Record<ThemeName, { red: string; amber: string; ok: string; selected: string }> = {
  light: { red: "#E0352B", amber: "#F2A007", ok: "#2E9E5B", selected: "#1B5EAB" },
  dark: { red: "#FF4D42", amber: "#FFB224", ok: "#4CC27A", selected: "#5A9AE6" },
};

export const SPACE = { 0: "0px", 1: "4px", 2: "8px", 3: "12px", 4: "16px", 5: "20px", 6: "24px", 8: "32px" } as const;
export const RADIUS = { sm: "2px", md: "3px", lg: "4px" } as const; // squared, as the reference tools
export const FONT = {
  family: `"Inter", "Segoe UI", system-ui, -apple-system, "Helvetica Neue", Arial, sans-serif`,
  mono: `"JetBrains Mono", "SFMono-Regular", Menlo, Consolas, monospace`,
  size: { xs: "11px", sm: "12px", md: "13px", lg: "15px", xl: "18px" },
  weight: { regular: 400, medium: 500, semibold: 600 },
} as const;
export const MOTION = { fast: "80ms", normal: "160ms" } as const;
export const CONTROL_MIN_PX = 32; // mouse; WCAG 2.2 SC 2.5.8 needs >= 24
export const CONTROL_MIN_TOUCH_PX = 44; // touch screens (pointer: coarse): Apple HIG 44 pt, WCAG 2.2 SC 2.5.5

function kebab(s: string): string {
  return s.replace(/[A-Z0-9]/g, (m) => `-${m.toLowerCase()}`);
}

export function themeVars(theme: ThemeName): string {
  const c = COLORS[theme];
  const s = STATUS_3D[theme];
  const lines = Object.entries(c).map(([k, v]) => `--c-${kebab(k)}: ${v};`);
  lines.push(`--c-3d-red: ${s.red};`, `--c-3d-amber: ${s.amber};`, `--c-3d-ok: ${s.ok};`);
  return lines.join(" ");
}

/** All CSS custom properties; light by default, dark under [data-theme=dark] (no gradients by construction). */
export function tokensCss(): string {
  const common = [
    ...Object.entries(SPACE).map(([k, v]) => `--space-${k}: ${v};`),
    ...Object.entries(RADIUS).map(([k, v]) => `--radius-${k}: ${v};`),
    ...Object.entries(FONT.size).map(([k, v]) => `--fs-${k}: ${v};`),
    `--font: ${FONT.family};`,
    `--font-mono: ${FONT.mono};`,
    `--motion-fast: ${MOTION.fast};`,
    `--motion-normal: ${MOTION.normal};`,
    `--control-min: ${CONTROL_MIN_PX}px;`,
    `--control-min-touch: ${CONTROL_MIN_TOUCH_PX}px;`,
  ].join(" ");
  return `:root { ${common} ${themeVars("light")} color-scheme: light; }\n:root[data-theme="dark"] { ${themeVars("dark")} color-scheme: dark; }\n`;
}

// --- WCAG 2.2 relative luminance and contrast (SC 1.4.3, 1.4.11) ---
export function hexToRgb(hex: string): [number, number, number] {
  const m = /^#([0-9a-f]{6})$/i.exec(hex);
  if (!m?.[1]) throw new Error(`not a #rrggbb colour: ${hex}`);
  const n = parseInt(m[1], 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

export function luminance(hex: string): number {
  const [r, g, b] = hexToRgb(hex).map((v) => {
    const s = v / 255;
    return s <= 0.04045 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
  }) as [number, number, number];
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

export function contrast(a: string, b: string): number {
  const la = luminance(a);
  const lb = luminance(b);
  return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
}

export function hexToInt(hex: string): number {
  return parseInt(hex.slice(1), 16);
}
