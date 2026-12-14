import { useCallback, useEffect, useRef, useState } from "react";
import { api, startRun } from "./api";
import type {
  ModelInfo,
  RunDetail,
  RunEvent,
  RunParams,
  RunSummary,
  SuiteInfo,
} from "./types";

const DEFAULT_PARAMS: RunParams = { temperature: 0.2, top_p: 0.9, num_ctx: 4096, think: false, num_gpu: null };

interface TaskState {
  status: "pending" | "running" | "done";
  score?: number;
  tok_s?: number | null;
  latency_ms?: number;
  error?: string;
}

export default function App() {
  const [suites, setSuites] = useState<SuiteInfo[]>([]);
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [history, setHistory] = useState<RunSummary[]>([]);
  const [suiteKey, setSuiteKey] = useState<string>("");
  const [selected, setSelected] = useState<string[]>([]);
  const [params, setParams] = useState<RunParams>(DEFAULT_PARAMS);
  const [unload, setUnload] = useState(true);

  const [running, setRunning] = useState(false);
  const [progress, setProgress] = useState<Record<string, Record<string, TaskState>>>({});
  const [detail, setDetail] = useState<RunDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const refreshHistory = useCallback(async () => {
    setHistory(await api.runs());
  }, []);

  useEffect(() => {
    (async () => {
      try {
        const [s, m] = await Promise.all([api.suites(), api.models()]);
        setSuites(s);
        setModels(m);
        setSuiteKey(s[0]?.key ?? "");
        await refreshHistory();
      } catch (e) {
        setError((e as Error).message);
      }
    })();
  }, [refreshHistory]);

  const suite = suites.find((s) => s.key === suiteKey);

  function toggleModel(name: string) {
    setSelected((s) => (s.includes(name) ? s.filter((x) => x !== name) : [...s, name]));
  }

  async function run() {
    if (!suiteKey || selected.length === 0) return;
    setError(null);
    setDetail(null);
    setRunning(true);
    const init: Record<string, Record<string, TaskState>> = {};
    for (const m of selected) {
      init[m] = {};
      for (const t of suite?.tasks ?? []) init[m][t.id] = { status: "pending" };
    }
    setProgress(init);

    const controller = new AbortController();
    abortRef.current = controller;
    let runId: number | null = null;

    const onEvent = (e: RunEvent) => {
      if (e.type === "run_start") runId = e.run_id;
      else if (e.type === "task_start")
        setProgress((p) => ({ ...p, [e.model]: { ...p[e.model], [e.task_id]: { status: "running" } } }));
      else if (e.type === "task_done")
        setProgress((p) => ({
          ...p,
          [e.model]: {
            ...p[e.model],
            [e.task_id]: { status: "done", score: e.score, tok_s: e.tok_s, latency_ms: e.latency_ms },
          },
        }));
      else if (e.type === "error")
        setProgress((p) => ({
          ...p,
          [e.model]: { ...p[e.model], [e.task_id]: { status: "done", error: e.detail } },
        }));
    };

    try {
      await startRun({ suite: suiteKey, models: selected, params, unload_between: unload }, onEvent, controller.signal);
      if (runId != null) setDetail(await api.run(runId));
      await refreshHistory();
    } catch (e) {
      if ((e as Error).name !== "AbortError") setError((e as Error).message);
    } finally {
      abortRef.current = null;
      setRunning(false);
    }
  }

  async function openRun(id: number) {
    setError(null);
    setDetail(await api.run(id));
    setProgress({});
  }

  async function removeRun(id: number) {
    if (!confirm("¿Eliminar esta ejecución?")) return;
    await api.deleteRun(id);
    if (detail?.id === id) setDetail(null);
    await refreshHistory();
  }

  const canRun = !!suiteKey && selected.length > 0 && !running;

  return (
    <div className="app">
      <aside className="panel left">
        <h1>ModelBench</h1>
        <p className="sub">Evaluación local y reproducible de modelos sobre Ollama.</p>

        <h3>Suite</h3>
        <select value={suiteKey} onChange={(e) => setSuiteKey(e.target.value)} disabled={running}>
          {suites.map((s) => (
            <option key={s.key} value={s.key}>
              {s.name} ({s.task_count})
            </option>
          ))}
        </select>
        {suite && <p className="hint">{suite.description}</p>}

        <h3>Modelos</h3>
        <div className="models">
          {models.map((m) => (
            <label key={m.name} className="chk">
              <input type="checkbox" checked={selected.includes(m.name)} onChange={() => toggleModel(m.name)} disabled={running} />
              <span>{m.name}</span>
              <small>{m.parameter_size ?? ""}</small>
            </label>
          ))}
          {models.length === 0 && <p className="hint">No hay modelos en Ollama.</p>}
        </div>

        <h3>Parámetros</h3>
        <label className="field">
          Temperatura <b>{params.temperature}</b>
          <input type="range" min={0} max={1} step={0.05} value={params.temperature}
            onChange={(e) => setParams({ ...params, temperature: Number(e.target.value) })} disabled={running} />
        </label>
        <label className="field">
          Contexto <b>{params.num_ctx}</b>
          <input type="range" min={512} max={16384} step={512} value={params.num_ctx}
            onChange={(e) => setParams({ ...params, num_ctx: Number(e.target.value) })} disabled={running} />
        </label>
        <label className="chk">
          <input type="checkbox" checked={params.think}
            onChange={(e) => setParams({ ...params, think: e.target.checked })} disabled={running} />
          <span>Razonamiento (think)</span>
        </label>
        <label className="chk">
          <input type="checkbox" checked={unload} onChange={(e) => setUnload(e.target.checked)} disabled={running} />
          <span>Descargar modelo antes del siguiente</span>
        </label>

        <div className="actions">
          {running ? (
            <button className="danger" onClick={() => abortRef.current?.abort()}>■ Detener</button>
          ) : (
            <button className="primary" onClick={run} disabled={!canRun}>Ejecutar evaluación</button>
          )}
        </div>
        {error && <div className="error">{error}</div>}
      </aside>

      <main className="panel main">
        {detail ? (
          <RunResults detail={detail} />
        ) : running ? (
          <LiveProgress suite={suite} progress={progress} />
        ) : (
          <div className="empty">
            <h2>Selecciona suite y modelos</h2>
            <p>Ejecuta una evaluación determinista y compara resultados con métricas reales.</p>
          </div>
        )}
      </main>

      <aside className="panel right">
        <h3>Historial</h3>
        {history.length === 0 && <p className="hint">Sin ejecuciones todavía.</p>}
        {history.map((r) => (
          <div key={r.id} className={`run-item ${detail?.id === r.id ? "active" : ""}`} onClick={() => openRun(r.id)}>
            <div>
              <strong>#{r.id} · {r.suite_key}</strong>
              <div className="meta">{r.models.join(", ")}</div>
              <div className="meta">{new Date(r.created_at).toLocaleString()} · {r.status}</div>
            </div>
            <button className="ghost danger" onClick={(e) => { e.stopPropagation(); removeRun(r.id); }}>✕</button>
          </div>
        ))}
      </aside>
    </div>
  );
}

function LiveProgress({ suite, progress }: { suite?: SuiteInfo; progress: Record<string, Record<string, TaskState>> }) {
  return (
    <div className="progress">
      <h2>En curso…</h2>
      {Object.entries(progress).map(([model, tasks]) => (
        <div key={model} className="progress-model">
          <h3>{model}</h3>
          <table>
            <thead><tr><th>Tarea</th><th>Estado</th><th>Score</th><th>tok/s</th><th>ms</th></tr></thead>
            <tbody>
              {(suite?.tasks ?? []).map((t) => {
                const s = tasks[t.id] ?? { status: "pending" as const };
                return (
                  <tr key={t.id}>
                    <td>{t.id}</td>
                    <td>{s.status}</td>
                    <td>{s.score != null ? s.score.toFixed(2) : "—"}</td>
                    <td>{s.tok_s != null ? s.tok_s : "—"}</td>
                    <td>{s.latency_ms != null ? s.latency_ms.toFixed(0) : "—"}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      ))}
    </div>
  );
}

function RunResults({ detail }: { detail: RunDetail }) {
  return (
    <div className="results">
      <div className="results-head">
        <h2>Ejecución #{detail.id} · {detail.suite_key}</h2>
        <div className="exports">
          <a href={api.exportUrl(detail.id, "md")} target="_blank" rel="noreferrer">Markdown</a>
          <a href={api.exportUrl(detail.id, "csv")} target="_blank" rel="noreferrer">CSV</a>
          <a href={api.exportUrl(detail.id, "json")} target="_blank" rel="noreferrer">JSON</a>
        </div>
      </div>
      <table className="scores">
        <thead>
          <tr><th>Modelo</th><th>Score medio</th><th>Latencia media (ms)</th><th>tok/s medio</th><th>VRAM (MB)</th></tr>
        </thead>
        <tbody>
          {detail.scores.map((s) => (
            <tr key={s.model}>
              <td>{s.model}</td>
              <td className="big">{s.avg_score.toFixed(3)}</td>
              <td>{s.avg_latency_ms.toFixed(0)}</td>
              <td>{s.avg_tok_s ?? "—"}</td>
              <td>{s.vram_mb ?? "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <h3>Detalle</h3>
      <table>
        <thead><tr><th>Modelo</th><th>Tarea</th><th>Score</th><th>tok/s</th><th>ms</th></tr></thead>
        <tbody>
          {detail.results.map((r) => (
            <tr key={r.id}>
              <td>{r.model}</td>
              <td>{r.task_id}</td>
              <td>{r.error ? <span className="err">error</span> : r.score.toFixed(2)}</td>
              <td>{r.tok_s ?? "—"}</td>
              <td>{r.latency_ms?.toFixed(0) ?? "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
