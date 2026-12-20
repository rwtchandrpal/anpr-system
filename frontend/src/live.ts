// Live updates for the guard screen: Server-Sent Events from /api/events/stream.
import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import type { CameraStatus, Entry } from "./api";

export type LiveState = "connecting" | "live" | "stale";

/** No event (not even the 20 s ping) for this long means the stream is dead. */
const STALE_AFTER_MS = 45_000;
/** Wait this long before opening a new stream after one failed. */
const RECONNECT_MS = 3_000;

interface Handlers {
  onEntry: (entry: Entry, kind: "created" | "updated") => void;
}

/**
 * Opens one EventSource for the page. On every (re)connect it refetches today's entries and
 * the camera list, because events sent while disconnected are not replayed.
 *
 * The browser's own retry is not enough: it gives up after an error response (e.g. 502 from
 * a proxy while the API restarts), and a stream that hangs open sends nothing at all. So a
 * closed stream, or one silent for 45 s, is replaced with a new one.
 */
export function useLiveEvents({ onEntry }: Handlers): {
  state: LiveState;
  cameras: Map<number, CameraStatus>;
  setCameras: (list: CameraStatus[]) => void;
} {
  const client = useQueryClient();
  const handler = useRef(onEntry);
  handler.current = onEntry;
  const [state, setState] = useState<LiveState>("connecting");
  const [cameras, setCameraMap] = useState(new Map<number, CameraStatus>());
  const lastEvent = useRef(Date.now());
  const [generation, setGeneration] = useState(0);

  useEffect(() => {
    let reconnect: number | undefined;
    const restart = () => {
      if (reconnect === undefined) {
        reconnect = window.setTimeout(() => setGeneration((g) => g + 1), RECONNECT_MS);
      }
    };
    lastEvent.current = Date.now(); // a new stream gets the full 45 s
    const source = new EventSource("/api/events/stream", { withCredentials: true });
    const seen = () => {
      lastEvent.current = Date.now();
    };
    const refetch = () => {
      void client.invalidateQueries({ queryKey: ["entries"] });
      void client.invalidateQueries({ queryKey: ["cameras"] });
    };
    source.onopen = () => {
      seen();
      setState("live");
      refetch();
    };
    source.onerror = () => {
      setState("stale");
      if (source.readyState === EventSource.CLOSED) restart(); // the browser gave up
    };
    const entryListener = (kind: "created" | "updated") => (event: MessageEvent<string>) => {
      seen();
      setState("live");
      handler.current(JSON.parse(event.data) as Entry, kind);
      void client.invalidateQueries({ queryKey: ["entries"] });
    };
    const onCreated = entryListener("created");
    const onUpdated = entryListener("updated");
    const onCamera = (event: MessageEvent<string>) => {
      seen();
      const status = JSON.parse(event.data) as CameraStatus;
      setCameraMap((old) => new Map(old).set(status.camera_id, { ...old.get(status.camera_id), ...status }));
    };
    const onPing = () => {
      seen();
      setState("live");
    };
    source.addEventListener("entry.created", onCreated);
    source.addEventListener("entry.updated", onUpdated);
    source.addEventListener("camera.status", onCamera);
    source.addEventListener("ping", onPing);
    const timer = window.setInterval(() => {
      if (Date.now() - lastEvent.current > STALE_AFTER_MS) {
        setState("stale");
        source.close();
        restart();
      }
    }, 5_000);
    return () => {
      window.clearInterval(timer);
      window.clearTimeout(reconnect);
      source.close();
    };
  }, [client, generation]);

  const setCameras = (list: CameraStatus[]) =>
    setCameraMap(new Map(list.map((c) => [c.camera_id, c])));
  return { state, cameras, setCameras };
}
