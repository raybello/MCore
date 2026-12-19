// Live camera stream from SW-ORC `/ws/camera/{role}` (MCORE-270): Isaac Sim RTX frames bridged from RBPC, or the
// synthetic CameraSim frame at 2 Hz without the bridge. One binary message per frame:
//   uint32 big-endian header length N | N bytes UTF-8 JSON header | pixels: gray8 (w x h) for the mono measurement
//   cameras (cam-scope, cam-up) or rgb8 (w x h x 3) for the colour overview camera (cam-spare)
// The header carries `t_glass_ns` (bridge wall clock when the renderer delivered the frame), `t_orc_ns` (SW-ORC
// receipt) and `t_send_ns`. With bridge, SW-ORC and the browser on one host the clocks agree, so the glass-to-UI
// latency of a frame is Date.now() - t_glass_ns / 1e6 at the moment it is drawn.

/** Header of one camera frame (SW-ORC devices/isaac_camera.py wire format). */
export interface CameraFrameHeader {
  role: string;
  frame_id: number;
  t_glass_ns: number;
  t_orc_ns?: number;
  t_send_ns?: number;
  w: number;
  h: number;
  encoding: string;
  synthetic?: boolean;
}

/** A parsed camera frame. */
export interface CameraFrame {
  header: CameraFrameHeader;
  pixels: Uint8Array;
}

/** Bytes per pixel of each wire encoding. */
export const CHANNELS: Record<string, number> = { gray8: 1, rgb8: 3 };

/** Parse one `/ws/camera` binary message; throws on a malformed or truncated message. */
export function parseCameraFrame(buf: ArrayBuffer): CameraFrame {
  if (buf.byteLength < 4) throw new Error("camera frame shorter than its length prefix");
  const n = new DataView(buf).getUint32(0, false);
  if (4 + n > buf.byteLength) throw new Error("camera frame header truncated");
  const header = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n))) as CameraFrameHeader;
  const channels = CHANNELS[header.encoding];
  if (!channels) throw new Error(`unsupported camera encoding ${header.encoding}`);
  const size = header.w * header.h * channels;
  if (4 + n + size > buf.byteLength) throw new Error("camera frame pixels truncated");
  return { header, pixels: new Uint8Array(buf, 4 + n, size) };
}

/** gray8 -> RGBA for a canvas ImageData (`out` is reused when its size matches). */
export function grayToRgba(pixels: Uint8Array, out?: Uint8ClampedArray): Uint8ClampedArray {
  const rgba = out && out.length === pixels.length * 4 ? out : new Uint8ClampedArray(pixels.length * 4);
  for (let i = 0, j = 0; i < pixels.length; i++, j += 4) {
    const v = pixels[i]!;
    rgba[j] = v;
    rgba[j + 1] = v;
    rgba[j + 2] = v;
    rgba[j + 3] = 255;
  }
  return rgba;
}

/** rgb8 -> RGBA (`out` is reused when its size matches). */
export function rgbToRgba(pixels: Uint8Array, out?: Uint8ClampedArray): Uint8ClampedArray {
  const n = pixels.length / 3;
  const rgba = out && out.length === n * 4 ? out : new Uint8ClampedArray(n * 4);
  for (let i = 0, j = 0; i < pixels.length; i += 3, j += 4) {
    rgba[j] = pixels[i]!;
    rgba[j + 1] = pixels[i + 1]!;
    rgba[j + 2] = pixels[i + 2]!;
    rgba[j + 3] = 255;
  }
  return rgba;
}

/** A frame's pixels as RGBA for a canvas, whatever its encoding. */
export function frameToRgba(f: CameraFrame, out?: Uint8ClampedArray): Uint8ClampedArray {
  return f.header.encoding === "rgb8" ? rgbToRgba(f.pixels, out) : grayToRgba(f.pixels, out);
}

/** Rolling frame rate and glass-to-UI latency over the last `window` frames. */
export class StreamMeter {
  private readonly t: number[] = [];
  private readonly lat: number[] = [];

  constructor(private readonly window = 60) {}

  /** Record a frame drawn at `nowMs` (Date.now()) whose glass time is `tGlassNs`. */
  add(nowMs: number, tGlassNs: number): void {
    this.t.push(nowMs);
    this.lat.push(nowMs - tGlassNs / 1e6);
    if (this.t.length > this.window) this.t.shift();
    if (this.lat.length > this.window) this.lat.shift();
  }

  get frames(): number {
    return this.t.length;
  }

  /** Frames per second over the window (0 until two frames). */
  fps(): number {
    if (this.t.length < 2) return 0;
    const span = this.t[this.t.length - 1]! - this.t[0]!;
    return span > 0 ? ((this.t.length - 1) * 1000) / span : 0;
  }

  /** Latency percentile in ms (p in 0..100), NaN without frames. */
  latencyMs(p = 50): number {
    if (!this.lat.length) return Number.NaN;
    const s = [...this.lat].sort((a, b) => a - b);
    const i = Math.min(s.length - 1, Math.max(0, Math.round((p / 100) * (s.length - 1))));
    return s[i]!;
  }

  /** Short label for the camera inset, e.g. "30.2 fps · 21 ms". */
  label(): string {
    if (this.t.length < 2) return "";
    return `${this.fps().toFixed(1)} fps · ${Math.round(this.latencyMs(50))} ms`;
  }
}
