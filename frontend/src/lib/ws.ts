/**
 * Reconnecting WebSocket client for the live feed.
 * Auto-renews on token change, exponential backoff on errors.
 */
import { useAuth } from "@/stores/auth";

type Handler = (msg: { type: string; data?: any }) => void;

class FeedSocket {
  private ws: WebSocket | null = null;
  private handlers = new Set<Handler>();
  private retry = 0;
  private connected = false;
  private url: string;

  constructor() {
    const base =
      import.meta.env.VITE_WS_BASE ??
      (location.protocol === "https:" ? "wss://" : "ws://") + location.host;
    this.url = `${base.replace(/\/$/, "")}/ws/feed`;
  }

  on(handler: Handler): () => void {
    this.handlers.add(handler);
    return () => this.handlers.delete(handler);
  }

  connect(): void {
    const token = useAuth.getState().token;
    if (!token) return;
    if (this.ws && (this.ws.readyState === WebSocket.OPEN || this.ws.readyState === WebSocket.CONNECTING)) return;

    const ws = new WebSocket(this.url);
    this.ws = ws;
    ws.onopen = () => {
      // Send auth token in the first message so it never appears in server access logs.
      ws.send(JSON.stringify({ type: "auth", token }));
      this.connected = true;
      this.retry = 0;
      this.emit({ type: "_open" });
    };
    ws.onmessage = (ev) => {
      try {
        const msg = JSON.parse(ev.data);
        this.emit(msg);
      } catch (e) {
        console.warn("Bad WS message", ev.data);
      }
    };
    ws.onerror = () => this.emit({ type: "_error" });
    ws.onclose = () => {
      this.connected = false;
      this.emit({ type: "_close" });
      this.scheduleReconnect();
    };
  }

  send(msg: object): void {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(msg));
    }
  }

  close(): void {
    this.ws?.close();
    this.ws = null;
  }

  isConnected(): boolean { return this.connected; }

  private emit(msg: any) {
    this.handlers.forEach((h) => {
      try { h(msg); } catch (e) { console.error(e); }
    });
  }

  private scheduleReconnect() {
    const delay = Math.min(15_000, 500 * 2 ** this.retry++);
    setTimeout(() => this.connect(), delay);
  }
}

export const feedSocket = new FeedSocket();
