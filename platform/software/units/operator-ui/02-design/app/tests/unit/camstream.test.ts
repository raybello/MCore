import { describe, expect, it } from "vitest";
import { StreamMeter, frameToRgba, grayToRgba, parseCameraFrame, rgbToRgba } from "@/lib/camstream";

function message(header: object, pixels: Uint8Array): ArrayBuffer {
  const h = new TextEncoder().encode(JSON.stringify(header));
  const buf = new ArrayBuffer(4 + h.length + pixels.length);
  new DataView(buf).setUint32(0, h.length, false);
  new Uint8Array(buf, 4, h.length).set(h);
  new Uint8Array(buf, 4 + h.length).set(pixels);
  return buf;
}

describe("camera stream (MCORE-270)", () => {
  it("parses the SW-ORC wire format", () => {
    const px = new Uint8Array([1, 2, 3, 4, 5, 6]);
    const f = parseCameraFrame(message({ role: "cam-up", frame_id: 7, t_glass_ns: 1e15, w: 3, h: 2, encoding: "gray8" }, px));
    expect(f.header.frame_id).toBe(7);
    expect(Array.from(f.pixels)).toEqual([1, 2, 3, 4, 5, 6]);
  });

  it("rejects truncated or unsupported frames", () => {
    expect(() => parseCameraFrame(new ArrayBuffer(2))).toThrow(/length prefix/);
    const ok = message({ role: "r", frame_id: 1, t_glass_ns: 0, w: 4, h: 4, encoding: "gray8" }, new Uint8Array(3));
    expect(() => parseCameraFrame(ok)).toThrow(/pixels truncated/);
    const rgb = message({ role: "r", frame_id: 1, t_glass_ns: 0, w: 1, h: 1, encoding: "bgr16" }, new Uint8Array(3));
    expect(() => parseCameraFrame(rgb)).toThrow(/unsupported/);
    const bad = new ArrayBuffer(8);
    new DataView(bad).setUint32(0, 100, false);
    expect(() => parseCameraFrame(bad)).toThrow(/header truncated/);
  });

  it("expands gray to RGBA and reuses the buffer", () => {
    const out = grayToRgba(new Uint8Array([10, 200]));
    expect(Array.from(out)).toEqual([10, 10, 10, 255, 200, 200, 200, 255]);
    expect(grayToRgba(new Uint8Array([1, 2]), out)).toBe(out);
    expect(grayToRgba(new Uint8Array([1]), out)).not.toBe(out);
  });

  it("parses and expands rgb8 frames (cam-spare)", () => {
    const px = new Uint8Array([1, 2, 3, 4, 5, 6]);
    const f = parseCameraFrame(message({ role: "cam-spare", frame_id: 1, t_glass_ns: 0, w: 2, h: 1, encoding: "rgb8" }, px));
    expect(Array.from(frameToRgba(f))).toEqual([1, 2, 3, 255, 4, 5, 6, 255]);
    const out = rgbToRgba(px);
    expect(rgbToRgba(px, out)).toBe(out);
    const g = parseCameraFrame(message({ role: "cam-up", frame_id: 1, t_glass_ns: 0, w: 1, h: 1, encoding: "gray8" }, new Uint8Array([9])));
    expect(Array.from(frameToRgba(g))).toEqual([9, 9, 9, 255]);
  });

  it("measures frame rate and glass-to-UI latency", () => {
    const m = new StreamMeter(10);
    expect(m.fps()).toBe(0);
    expect(Number.isNaN(m.latencyMs())).toBe(true);
    expect(m.label()).toBe("");
    for (let i = 0; i < 20; i++) {
      const now = 1000 + i * 33.333;
      m.add(now, (now - 20 - (i % 3)) * 1e6); // 20-22 ms behind the glass
    }
    expect(m.frames).toBe(10);
    expect(m.fps()).toBeCloseTo(30, 1);
    expect(m.latencyMs(50)).toBeCloseTo(21, 0);
    expect(m.latencyMs(100)).toBeCloseTo(22, 0);
    expect(m.label()).toMatch(/^30\.0 fps · 21 ms$/);
  });
});
