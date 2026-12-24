// Player replay buffer (SW-UI-R22): the last 10 min of received state frames, scrubbed and replayed in the 3D view
// without sending anything to SW-ORC. Time base = the cell clock `t` of each frame (simulated or real seconds).
import type { StateFrameData } from "@/types/api";

export const REPLAY_SECONDS = 600;
export const REPLAY_CAPACITY = REPLAY_SECONDS * 30; // 18 000 frames at 30 Hz

export class FrameBuffer {
  private readonly buf: (StateFrameData | undefined)[];
  private head = 0;
  private count = 0;

  constructor(readonly capacity = REPLAY_CAPACITY) {
    this.buf = new Array<StateFrameData | undefined>(capacity);
  }

  get size(): number {
    return this.count;
  }

  push(f: StateFrameData): void {
    const last = this.last();
    if (last && f.t < last.t) this.clear(); // the cell clock restarted (new simulated cell)
    this.buf[this.head] = f;
    this.head = (this.head + 1) % this.capacity;
    this.count = Math.min(this.count + 1, this.capacity);
  }

  clear(): void {
    this.head = 0;
    this.count = 0;
    this.buf.fill(undefined);
  }

  at(i: number): StateFrameData | undefined {
    if (i < 0 || i >= this.count) return undefined;
    return this.buf[(this.head - this.count + i + this.capacity) % this.capacity];
  }

  first(): StateFrameData | undefined {
    return this.at(0);
  }

  last(): StateFrameData | undefined {
    return this.at(this.count - 1);
  }

  /** Index of the last frame with t <= time (binary search; frames are in time order). */
  indexAt(time: number): number {
    let lo = 0;
    let hi = this.count - 1;
    if (hi < 0) return -1;
    if (time <= this.at(0)!.t) return 0;
    while (lo < hi) {
      const mid = (lo + hi + 1) >> 1;
      if (this.at(mid)!.t <= time) lo = mid;
      else hi = mid - 1;
    }
    return lo;
  }

  span(): [number, number] | null {
    const a = this.first();
    const b = this.last();
    return a && b ? [a.t, b.t] : null;
  }
}

export type PlayerMode = "live" | "replay";

/** Replay speeds; the fast ones are for playing a recorded run trajectory (hours of cell time, MCORE-261). */
export const REPLAY_SPEEDS = [0.25, 0.5, 1, 2, 4, 10, 30, 100] as const;

/** A recorded run loaded into the player instead of the live buffer (GET /runs/{id}/trajectory, MCORE-261). */
export interface Playback {
  runId: string;
  label: string;
}

/** Fill a buffer from a run trajectory (frames in time order). */
export function bufferFrom(frames: StateFrameData[]): FrameBuffer {
  const b = new FrameBuffer(Math.max(1, frames.length));
  for (const f of frames) b.push(f);
  return b;
}

/**
 * Replay cursor: advances by wall time x speed and stops at the newest frame. Its source is the live buffer, or a
 * recorded run (`load`): then the player plays that run and nothing from the live stream; `goLive` returns.
 */
export class ReplayCursor {
  mode: PlayerMode = "live";
  time = 0;
  playing = false;
  speed = 1;
  playback: Playback | null = null;
  private frames: FrameBuffer;

  constructor(private readonly live: FrameBuffer) {
    this.frames = live;
  }

  /** The buffer the player scrubs (the recorded run while one is loaded, else the live buffer). */
  buffer(): FrameBuffer {
    return this.frames;
  }

  /** Play a recorded run: replay mode at its first frame, paused. */
  load(buf: FrameBuffer, playback: Playback): void {
    this.frames = buf;
    this.playback = playback;
    this.mode = "replay";
    this.playing = false;
    this.time = buf.span()?.[0] ?? 0;
  }

  enterReplay(time?: number): void {
    const span = this.frames.span();
    if (!span) return;
    this.mode = "replay";
    this.time = clamp(time ?? span[1], span[0], span[1]);
  }

  goLive(): void {
    this.mode = "live";
    this.playing = false;
    this.frames = this.live;
    this.playback = null;
  }

  seek(time: number): void {
    this.enterReplay(time);
  }

  stepFrames(n: number): void {
    if (this.mode !== "replay") this.enterReplay();
    const i = this.frames.indexAt(this.time) + n;
    const f = this.frames.at(Math.max(0, Math.min(this.frames.size - 1, i)));
    if (f) this.time = f.t;
    this.playing = false;
  }

  tick(dtSeconds: number): void {
    if (this.mode !== "replay" || !this.playing) return;
    const span = this.frames.span();
    if (!span) return;
    this.time = Math.min(span[1], this.time + dtSeconds * this.speed);
    if (this.time >= span[1]) this.playing = false;
  }

  frame(): StateFrameData | undefined {
    if (this.mode === "live") return this.live.last();
    return this.frames.at(this.frames.indexAt(this.time));
  }
}

function clamp(v: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, v));
}
