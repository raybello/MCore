// Reconnecting WebSocket for /ws/state (30-60 Hz frames) and /ws (events), SW-UI-R20: back-off 0.5 s doubling to
// 5 s, stale after 500 ms without a message, no command is ever sent over these sockets (they are read-only).

export interface SocketLike {
  onopen: ((ev: unknown) => void) | null;
  onmessage: ((ev: { data: unknown }) => void) | null;
  onclose: ((ev: { code: number }) => void) | null;
  onerror: ((ev: unknown) => void) | null;
  close(): void;
}

export type SocketFactory = (url: string) => SocketLike;

export type LinkState = "connecting" | "live" | "stale" | "down" | "closed";

export interface Timers {
  now(): number;
  setTimeout(fn: () => void, ms: number): unknown;
  clearTimeout(h: unknown): void;
}

export const realTimers: Timers = {
  now: () => (typeof performance !== "undefined" ? performance.now() : Date.now()),
  setTimeout: (fn, ms) => setTimeout(fn, ms),
  clearTimeout: (h) => clearTimeout(h as ReturnType<typeof setTimeout>),
};

export const BACKOFF_MIN_MS = 500;
export const BACKOFF_MAX_MS = 5000;
export const STALE_MS = 500;

export function nextBackoff(cur: number): number {
  return Math.min(BACKOFF_MAX_MS, Math.max(BACKOFF_MIN_MS, cur * 2));
}

export class ReconnectingSocket<T> {
  state: LinkState = "closed";
  lastMessageAt = 0;
  received = 0;
  reconnects = 0;
  private sock: SocketLike | null = null;
  private backoff = BACKOFF_MIN_MS / 2;
  private retryTimer: unknown = null;
  private staleTimer: unknown = null;
  private stopped = true;
  private readonly listeners = new Set<(msg: T) => void>();
  private readonly stateListeners = new Set<(s: LinkState) => void>();

  constructor(
    private readonly url: () => string,
    private readonly factory: SocketFactory,
    private readonly timers: Timers = realTimers,
    private readonly parse: (raw: unknown) => T | null = defaultParse as (raw: unknown) => T | null,
  ) {}

  onMessage(fn: (msg: T) => void): () => void {
    this.listeners.add(fn);
    return () => this.listeners.delete(fn);
  }

  onState(fn: (s: LinkState) => void): () => void {
    this.stateListeners.add(fn);
    return () => this.stateListeners.delete(fn);
  }

  start(): void {
    this.stopped = false;
    this.open();
  }

  stop(): void {
    this.stopped = true;
    this.timers.clearTimeout(this.retryTimer);
    this.timers.clearTimeout(this.staleTimer);
    const s = this.sock;
    this.sock = null;
    s?.close();
    this.setState("closed");
  }

  private setState(s: LinkState): void {
    if (s === this.state) return;
    this.state = s;
    for (const fn of this.stateListeners) fn(s);
  }

  private open(): void {
    if (this.stopped) return;
    this.setState("connecting");
    let s: SocketLike;
    try {
      s = this.factory(this.url());
    } catch {
      this.scheduleRetry();
      return;
    }
    this.sock = s;
    s.onopen = () => {
      this.backoff = BACKOFF_MIN_MS / 2;
      this.armStale();
    };
    s.onmessage = (ev) => {
      const msg = this.parse(ev.data);
      if (msg === null) return;
      this.lastMessageAt = this.timers.now();
      this.received += 1;
      this.setState("live");
      this.armStale();
      for (const fn of this.listeners) fn(msg);
    };
    s.onerror = () => undefined;
    s.onclose = () => {
      if (this.sock !== s) return;
      this.sock = null;
      this.timers.clearTimeout(this.staleTimer);
      if (this.stopped) return;
      this.setState("down");
      this.scheduleRetry();
    };
  }

  private armStale(): void {
    this.timers.clearTimeout(this.staleTimer);
    this.staleTimer = this.timers.setTimeout(() => {
      if (this.state === "live" || this.state === "connecting") this.setState("stale");
    }, STALE_MS);
  }

  private scheduleRetry(): void {
    this.backoff = nextBackoff(this.backoff);
    this.reconnects += 1;
    this.retryTimer = this.timers.setTimeout(() => this.open(), this.backoff);
  }

  /** The back-off that the next retry will use (ms), for display and tests. */
  get currentBackoffMs(): number {
    return this.backoff;
  }
}

export function defaultParse(raw: unknown): unknown {
  if (typeof raw !== "string") return null;
  try {
    return JSON.parse(raw) as unknown;
  } catch {
    return null;
  }
}

/** ws:// or wss:// URL for an API path, from the cell's http(s) origin. */
export function wsUrl(cellOrigin: string, path: string, token: string, query: Record<string, string | number> = {}): string {
  const u = new URL(`/api/v1${path}`, cellOrigin);
  u.protocol = u.protocol === "https:" ? "wss:" : "ws:";
  u.searchParams.set("token", token);
  for (const [k, v] of Object.entries(query)) u.searchParams.set(k, String(v));
  return u.toString();
}

/** The browser WebSocket behind the SocketLike interface (assigning handlers is all ReconnectingSocket does). */
export const browserSocket: SocketFactory = (url) => new WebSocket(url) as unknown as SocketLike;
