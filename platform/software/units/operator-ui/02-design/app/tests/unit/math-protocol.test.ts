import { describe, expect, it } from "vitest";
import { IDENTITY, J1_ORIGIN_MM, baseFromLink1, absentToolUnits, flangePose, followerPose, invertRigid, toolPlacement, apply, articulationIndex, articulationMatrix, articulationValues, multiply, rotZ, translation, viewDirection, waferPose } from "@/twin/math";
import {
  contentSecurityPolicy,
  contentType,
  inlineScriptHashes,
  isApiPath,
  navigationAllowed,
  normalizeCell,
  proxyTarget,
  staticPath,
} from "../../electron/protocol";

describe("twin pose math (SW-UI-R05)", () => {
  it("composes row-major matrices", () => {
    expect(multiply(IDENTITY, translation(1, 2, 3))).toEqual(translation(1, 2, 3));
    const p = apply(multiply(translation(10, 0, 0), rotZ(90)), [1, 0, 0]);
    expect(p[0]).toBeCloseTo(10);
    expect(p[1]).toBeCloseTo(1);
  });
  it("lids translate with the value, clamped to 0..1", () => {
    const a = { unit: "CTS-SPN", parts: ["M07 lid"], translate: [0, 0, 55] };
    expect(apply(articulationMatrix(a, 1), [0, 0, 0])[2]).toBeCloseTo(55);
    expect(apply(articulationMatrix(a, 0.5), [0, 0, 0])[2]).toBeCloseTo(27.5);
    expect(apply(articulationMatrix(a, 7), [0, 0, 0])[2]).toBeCloseTo(55);
    expect(apply(articulationMatrix(a, Number.NaN), [0, 0, 0])[2]).toBeCloseTo(0);
  });
  it("the CUR lid turns about its hinge (pivot fixed)", () => {
    const a = { unit: "CUR-HOT", parts: ["S05 lid pan"], rotate_y_deg: -85, pivot: [100, 0, 343] };
    const m = articulationMatrix(a, 1);
    const piv = apply(m, [100, 50, 343]);
    expect(piv[0]).toBeCloseTo(100);
    expect(piv[2]).toBeCloseTo(343);
    const tip = apply(m, [200, 0, 343]); // 100 mm along +X from the hinge swings up
    expect(tip[2]).toBeCloseTo(343 + 100 * Math.sin((85 * Math.PI) / 180), 3);
    expect(articulationMatrix({ unit: "x", parts: [] }, 1)).toEqual(IDENTITY);
  });
  it("articulation values and index", () => {
    expect(articulationValues({ "CTS-SPN.lid": 1, "WET-EXH.shutter": "open" }, ["CTS-SPN.lid", "WET-EXH.shutter", "x"])).toEqual({ "CTS-SPN.lid": 1, "WET-EXH.shutter": 0, x: 0 });
    const idx = articulationIndex({ "CTS-SPN.lid": { unit: "CTS-SPN", parts: ["M07 lid", "M08 lid arm"] } });
    expect(idx.get("CTS-SPN/M08 lid arm")).toBe("CTS-SPN.lid");
    expect(articulationIndex(undefined).size).toBe(0);
  });
  it("wafers sit on their seat or ride the paddle", () => {
    const seats = { "WIO-CAS:1": { xyz: [130, 120, 366], heading_deg: -110 } };
    const m = waferPose("WIO-CAS:1", seats, undefined)!;
    expect(apply(m, [0, 0, 0])).toEqual([130, 120, 366]);
    expect(waferPose("PADDLE", seats, { wafer: translation(1, 2, 3) })).toEqual(translation(1, 2, 3));
    expect(waferPose("PADDLE", seats, { "fork-tines": translation(4, 5, 6) })).toEqual(translation(4, 5, 6));
    expect(waferPose("PADDLE", seats, undefined)).toBeNull();
    expect(waferPose("NOWHERE", seats, undefined)).toBeNull();
  });
  it("parked tool units are absent when the tool is elsewhere", () => {
    const tu = { fork: { unit: "ARM-WEE", at: "RCK:5" }, scribe: { unit: "PRS-T1S", at: "DOCK" } };
    expect([...absentToolUnits(tu, { fork: "FLANGE", scribe: "DOCK" })]).toEqual(["ARM-WEE"]);
    expect(absentToolUnits(tu, {}).size).toBe(0);
  });
  it("rigid inverse and followers: a part modelled at the park pose moves with its body", () => {
    const park = multiply(translation(480, 366, 453), rotZ(30));
    expect(multiply(park, invertRigid(park)).map((x) => Math.round(x * 1e9) / 1e9 + 0)).toEqual(IDENTITY);
    const now = multiply(translation(100, 0, 0), park);
    const p = apply(followerPose(now, park), [480, 366, 453]); // a point on the part at the park pose
    expect(p[0]).toBeCloseTo(580);
    expect(p[2]).toBeCloseTo(453);
  });
  it("tools: parked as exported, on the flange rigidly, hidden elsewhere", () => {
    const mount = { at: "RCK:2", flange_at_park: translation(290, 310, 400) };
    expect(toolPlacement("RCK:2", mount, {})).toEqual({ visible: true, matrix: IDENTITY });
    const on = toolPlacement("FLANGE", mount, { "tool-docking": translation(500, 310, 450) });
    expect(on.visible).toBe(true);
    expect(apply(on.matrix, [290, 310, 400])).toEqual([500, 310, 450]);
    expect(toolPlacement("FLANGE", mount, {}).visible).toBe(false);
    expect(toolPlacement("DOCK", mount, {}).visible).toBe(false);
    expect(toolPlacement(undefined, mount, {}).visible).toBe(true);
    expect(toolPlacement("FLANGE", undefined, {}).visible).toBe(true);
    expect(flangePose({ "tool-none": IDENTITY })).toEqual(IDENTITY);
    expect(flangePose(undefined)).toBeNull();
  });
  it("base_link from link1 and J1", () => {
    const base = multiply(translation(480, 400, 392.53), rotZ(90));
    const link1 = multiply(base, multiply(translation(...J1_ORIGIN_MM), rotZ(37)));
    const b = baseFromLink1(link1, 37);
    expect(apply(b, [0, 0, 0]).map((x) => Math.round(x * 1e6) / 1e6)).toEqual([480, 400, 392.53]);
  });
  it("named views", () => {
    expect(viewDirection("front")).toEqual([0, -1, 0]);
    expect(viewDirection("top")[2]).toBe(1);
    expect(viewDirection("right")).toEqual([1, 0, 0]);
    expect(viewDirection("left")).toEqual([-1, 0, 0]);
    expect(viewDirection("back")).toEqual([0, 1, 0]);
    expect(viewDirection("iso")[2]).toBeGreaterThan(0);
  });
});

describe("Electron app:// protocol helpers (SW-UI-R24, R33)", () => {
  const files = new Set(["index.html", "404.html", "_next/static/x.js", "runs.html", "dir/index.html"]);
  const exists = (r: string) => files.has(r);
  it("serves files inside the export only", () => {
    expect(staticPath("/", exists)).toBe("index.html");
    expect(staticPath("/_next/static/x.js?v=1", exists)).toBe("_next/static/x.js");
    expect(staticPath("/runs", exists)).toBe("runs.html");
    expect(staticPath("/dir", exists)).toBe("dir/index.html");
    expect(staticPath("/../etc/passwd", exists)).toBeNull();
    expect(staticPath("/%2e%2e/secret", exists)).toBeNull();
    expect(staticPath("/a\\b", exists)).toBeNull();
    expect(staticPath("/%00", exists)).toBeNull();
    expect(staticPath("/%E0%A4%A", exists)).toBeNull();
    expect(staticPath("/missing", exists)).toBeNull();
  });
  it("content types", () => {
    expect(contentType("a.html")).toContain("text/html");
    expect(contentType("a.JS")).toContain("javascript");
    expect(contentType("a.bin")).toBe("application/octet-stream");
    expect(contentType("m.glb")).toBe("model/gltf-binary");
    expect(contentType("noext")).toBe("application/octet-stream");
  });
  it("proxies only /api/v1 to the connected cell", () => {
    expect(isApiPath("/api/v1/status")).toBe(true);
    expect(isApiPath("/api/v1")).toBe(true);
    expect(isApiPath("/api/v10")).toBe(false);
    expect(isApiPath("/index.html")).toBe(false);
    expect(proxyTarget("app://mcore/api/v1/plan?x=1", "http://10.0.0.5:8000")).toBe("http://10.0.0.5:8000/api/v1/plan?x=1");
    expect(() => proxyTarget("app://mcore/api/v1/plan", "file:///etc")).toThrow();
  });
  it("normalises cell addresses", () => {
    expect(normalizeCell("169.254.42.1:8000")).toBe("http://169.254.42.1:8000");
    expect(normalizeCell(" https://cell.local/ ")).toBe("https://cell.local");
    expect(() => normalizeCell("ftp://x")).toThrow();
  });
  it("CSP: hashed inline scripts, connections only to the cell, no objects or framing", () => {
    const csp = contentSecurityPolicy(["abc="], "http://10.0.0.5:8000");
    expect(csp).toContain("script-src 'self' 'sha256-abc=';");
    expect(csp).not.toContain("unsafe-eval"); // PM review Q3: validators are precompiled
    expect(csp).toContain("connect-src 'self' http://10.0.0.5:8000 ws://10.0.0.5:8000");
    expect(csp).toContain("object-src 'none'");
    expect(csp).toContain("frame-ancestors 'none'");
    expect(csp).not.toContain("script-src 'self' 'unsafe-inline'");
    expect(contentSecurityPolicy([], "https://cell")).toContain("wss://cell");
  });
  it("navigation stays on app://mcore", () => {
    expect(navigationAllowed("app://mcore/x")).toBe(true);
    expect(navigationAllowed("https://evil.example/")).toBe(false);
    expect(navigationAllowed("app://other/")).toBe(false);
    expect(navigationAllowed("not a url")).toBe(false);
  });
  it("hashes inline scripts only", () => {
    const h = inlineScriptHashes('<script src="/a.js"></script><script>a()</script><script type="x"></script><script id="b">b()</script>', (s) => `H(${s})`);
    expect(h).toEqual(["H(a())", "H(b())"]);
  });
});
