/** Connection state for the header indicator, fed by the query cache. */
import { useSyncExternalStore } from "react";

export interface Connection {
  /** null until the first request completes. */
  ok: boolean | null;
  message: string;
  baseUrl: string | null;
}

let state: Connection = { ok: null, message: "", baseUrl: null };
const listeners = new Set<() => void>();

export function setConnection(next: Partial<Connection>) {
  const merged = { ...state, ...next };
  if (merged.ok === state.ok && merged.message === state.message && merged.baseUrl === state.baseUrl) return;
  state = merged;
  listeners.forEach((l) => l());
}

export function resetConnection() {
  setConnection({ ok: null, message: "" });
}

export function useConnection(): Connection {
  return useSyncExternalStore(
    (l) => {
      listeners.add(l);
      return () => listeners.delete(l);
    },
    () => state,
    () => state,
  );
}
