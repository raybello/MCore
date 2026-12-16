import { describe, expect, it } from "vitest";
import { BACKOFF_MAX_MS, BACKOFF_MIN_MS, ReconnectingSocket, STALE_MS, defaultParse, nextBackoff, wsUrl, type SocketLike, type Timers } from "@/lib/socket";
import { FrameBuffer, ReplayCursor } from "@/lib/replay";
import type { StateFrameData } from "@/types/api";

class FakeTimers implements Timers {
  t = 0;
  private q: Array<{ at: number; fn: () => void; id: number }> = [];
  private id = 0;
  now() {
    return this.t;
  }
  setTimeout(fn: () => void, ms: number) {
    const id = ++this.id;
    this.q.push({ at: this.t + ms, fn, id });
    return id;
  }
  clearTimeout(h: unknown) {
    this.q = this.q.filter((x) => x.id !== h);
  }
  advance(ms: number) {
    const end = this.t + ms;
    for (;;) {
      this.q.sort((a, b) => a.at - b.at);
      const n = this.q[0];
      if (!n || n.at > end) break;
      this.q.shift();
      this.t = n.at;
      n.fn();
    }
    this.t = end;
  }
}

class FakeSock implements SocketLike {
  onopen: ((ev: unknown) => void) | null = null;
  onmessage: ((ev: { data: unknown }) => void) | null = null;
  onclose: ((ev: { code: number }) => void) | null = null;
  onerror: ((ev: unknown) => void) | null = null;
  closed = false;
  constructor(readonly url: string) {}
  close() {
    this.closed = true;
    this.onclose?.({ code: 1000 });
  }
}

describe("ReconnectingSocket (SW-UI-R20)", () => {
  it("goes live on a message, stale after 500 ms, reconnects with back-off", () => {
    const timers = new FakeTimers();
    const socks: FakeSock[] = [];
    const states: string[] = [];
    const msgs: unknown[] = [];
    const rs = new ReconnectingSocket<{ v: number }>(() => "ws://x/api/v1/ws/state", (u) => {
      const s = new FakeSock(u);
      socks.push(s);
      return s;
    }, timers);
    rs.onState((s) => states.push(s));
    const off = rs.onMessage((m) => msgs.push(m));
    rs.start();
    expect(rs.state).toBe("connecting");
    socks[0]!.onopen?.({});
    socks[0]!.onmessage?.({ data: '{"v":1}' });
    socks[0]!.onmessage?.({ data: "not json" });
    socks[0]!.onmessage?.({ data: 42 });
    expect(rs.state).toBe("live");
    expect(msgs).toEqual([{ v: 1 }]);
    timers.advance(STALE_MS + 1);
    expect(rs.state).toBe("stale");
    socks[0]!.onclose?.({ code: 1006 });
    expect(rs.state).toBe("down");
    expect(rs.currentBackoffMs).toBe(BACKOFF_MIN_MS);
    timers.advance(BACKOFF_MIN_MS);
    expect(socks).toHaveLength(2);
    socks[1]!.onclose?.({ code: 1006 });
    expect(rs.currentBackoffMs).toBe(BACKOFF_MIN_MS * 2);
    off();
    rs.stop();
    expect(rs.state).toBe("closed");
    timers.advance(10_000);
    expect(socks).toHaveLength(2); // no retry after stop
    expect(states).toContain("stale");
  });
  it("back-off doubles and is capped", () => {
    expect(nextBackoff(250)).toBe(500);
    expect(nextBackoff(500)).toBe(1000);
    expect(nextBackoff(4000)).toBe(BACKOFF_MAX_MS);
    expect(nextBackoff(BACKOFF_MAX_MS)).toBe(BACKOFF_MAX_MS);
  });
  it("retries when the factory throws", () => {
    const timers = new FakeTimers();
    let n = 0;
    const rs = new ReconnectingSocket(() => "ws://x", () => {
      n += 1;
      throw new Error("no network");
    }, timers);
    rs.start();
    timers.advance(BACKOFF_MIN_MS);
    expect(n).toBe(2);
    rs.stop();
  });
  it("builds ws URLs with the token", () => {
    expect(wsUrl("http://cell:8000", "/ws/state", "t0k", { hz: 30 })).toBe("ws://cell:8000/api/v1/ws/state?token=t0k&hz=30");
    expect(wsUrl("https://cell", "/ws", "a b")).toBe("wss://cell/api/v1/ws?token=a+b");
    expect(defaultParse("[1]")).toEqual([1]);
  });
});

const frame = (t: number, seq = 0): StateFrameData => ({
  t,
  seq,
  packml: { state: "Execute", mode: "Production" },
  arm: { joints_deg: [t, 0, 0, 0, 0, 0], tcp_mm: [0, 0, 0], tool: "fork", parked: false, moving: true, speed_class: "free", fault: null },
  stages: { fine_mm: null, coarse_mm: null },
  stations: {},
  wafers: {},
  tools: {},
  alarms: [],
});

describe("FrameBuffer and ReplayCursor (SW-UI-R22)", () => {
  it("keeps the newest frames in a ring and finds by time", () => {
    const b = new FrameBuffer(4);
    expect(b.indexAt(1)).toBe(-1);
    expect(b.span()).toBeNull();
    for (let i = 0; i < 6; i++) b.push(frame(i));
    expect(b.size).toBe(4);
    expect(b.first()?.t).toBe(2);
    expect(b.last()?.t).toBe(5);
    expect(b.indexAt(3.5)).toBe(1);
    expect(b.indexAt(-1)).toBe(0);
    expect(b.indexAt(99)).toBe(3);
    expect(b.at(9)).toBeUndefined();
    b.push(frame(1)); // clock restarted: new cell
    expect(b.size).toBe(1);
  });
  it("replays without sending anything, stops at the newest frame", () => {
    const b = new FrameBuffer(100);
    for (let i = 0; i <= 10; i++) b.push(frame(i));
    const c = new ReplayCursor(b);
    expect(c.frame()?.t).toBe(10);
    c.seek(2);
    expect(c.mode).toBe("replay");
    expect(c.frame()?.t).toBe(2);
    c.playing = true;
    c.speed = 2;
    c.tick(1);
    expect(c.time).toBe(4);
    c.tick(100);
    expect(c.time).toBe(10);
    expect(c.playing).toBe(false);
    c.stepFrames(-3);
    expect(c.time).toBe(7);
    c.goLive();
    expect(c.mode).toBe("live");
    c.tick(1);
    c.stepFrames(1);
    expect(c.mode).toBe("replay");
    c.seek(-50);
    expect(c.time).toBe(0);
    const empty = new ReplayCursor(new FrameBuffer(3));
    empty.enterReplay(1);
    expect(empty.mode).toBe("live");
    empty.mode = "replay";
    empty.playing = true;
    empty.tick(1);
    expect(empty.time).toBe(0);
  });
});
