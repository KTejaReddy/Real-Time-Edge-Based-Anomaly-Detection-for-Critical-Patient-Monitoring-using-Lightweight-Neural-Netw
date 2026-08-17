import { useEffect, useRef, useState } from "react";
import type { WsMessage } from "./types";
import { auth } from "./api";

export type Channel = "vitals" | "alerts" | "devices" | "inference" | "notifications" | "system";

/**
 * Subscribes to the backend WebSocket (`/ws?token=...&channels=...`) and
 * dispatches `event` -> data. Reconnects with exponential backoff.
 */
export function useRealtime(channels: Channel[], onMessage?: (msg: WsMessage) => void) {
  const [connected, setConnected] = useState(false);
  const handlerRef = useRef(onMessage);
  handlerRef.current = onMessage;

  useEffect(() => {
    if (!auth.token) return;
    let ws: WebSocket | null = null;
    let retries = 0;
    let closed = false;
    let timer: ReturnType<typeof setTimeout> | undefined;

    const connect = () => {
      const chans = channels.join(",");
      const proto = window.location.protocol === "https:" ? "wss" : "ws";
      ws = new WebSocket(`${proto}://${window.location.host}/ws?token=${encodeURIComponent(auth.token)}&channels=${chans}`);

      ws.onopen = () => {
        retries = 0;
        setConnected(true);
      };
      ws.onmessage = (ev) => {
        try {
          const msg = JSON.parse(ev.data) as WsMessage;
          handlerRef.current?.(msg);
        } catch {
          /* ignore malformed frames */
        }
      };
      ws.onclose = () => {
        setConnected(false);
        if (closed) return;
        const delay = Math.min(1000 * 2 ** retries, 15000);
        retries += 1;
        timer = setTimeout(connect, delay);
      };
      ws.onerror = () => ws?.close();
    };

    connect();
    return () => {
      closed = true;
      if (timer) clearTimeout(timer);
      ws?.close();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [channels.join(",")]);

  return connected;
}
