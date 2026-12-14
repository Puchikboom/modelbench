import type { ModelInfo, RunDetail, RunEvent, RunParams, RunSummary, SuiteInfo } from "./types";

const BASE = "/api";

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(`${BASE}${path}`, { headers: { "Content-Type": "application/json" }, ...init });
  if (!r.ok) {
    let detail = `${r.status}`;
    try {
      const b = await r.json();
      if (b?.detail) detail = typeof b.detail === "string" ? b.detail : JSON.stringify(b.detail);
    } catch {
      /* ignore */
    }
    throw new Error(detail);
  }
  if (r.status === 204) return undefined as T;
  return (await r.json()) as T;
}

export const api = {
  suites: () => req<SuiteInfo[]>("/suites"),
  models: () => req<ModelInfo[]>("/models"),
  runs: () => req<RunSummary[]>("/runs"),
  run: (id: number) => req<RunDetail>(`/runs/${id}`),
  deleteRun: (id: number) => req<void>(`/runs/${id}`, { method: "DELETE" }),
  exportUrl: (id: number, format: "json" | "csv" | "md") => `${BASE}/runs/${id}/export?format=${format}`,
};

export async function startRun(
  payload: { suite: string; models: string[]; params: RunParams; unload_between: boolean },
  onEvent: (e: RunEvent) => void,
  signal: AbortSignal,
): Promise<void> {
  const resp = await fetch(`${BASE}/runs`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal,
  });
  if (!resp.ok || !resp.body) throw new Error(`No se pudo iniciar la ejecución (${resp.status})`);

  const reader = resp.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const parts = buffer.split("\n\n");
    buffer = parts.pop() ?? "";
    for (const part of parts) {
      const line = part.trim();
      if (!line.startsWith("data:")) continue;
      const json = line.slice(5).trim();
      if (!json) continue;
      try {
        onEvent(JSON.parse(json) as RunEvent);
      } catch {
        /* ignore */
      }
    }
  }
}
