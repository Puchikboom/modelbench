export interface TaskInfo {
  id: string;
  category: string;
  lang: string;
  prompt: string;
  checks: string[];
}

export interface SuiteInfo {
  key: string;
  name: string;
  description: string;
  task_count: number;
  tasks: TaskInfo[];
}

export interface ModelInfo {
  name: string;
  size: number;
  parameter_size: string | null;
  quantization: string | null;
}

export interface RunParams {
  temperature: number;
  top_p: number;
  num_ctx: number;
  think: boolean;
  num_gpu: number | null;
}

export interface RunSummary {
  id: number;
  suite_key: string;
  models: string[];
  status: "pending" | "running" | "done" | "error";
  created_at: string;
  finished_at: string | null;
  params: RunParams;
}

export interface ResultOut {
  id: number;
  model: string;
  task_id: string;
  category: string;
  lang: string;
  content: string;
  score: number;
  notes: string;
  latency_ms: number | null;
  tokens: number | null;
  tok_s: number | null;
  vram_mb: number | null;
  error: string | null;
}

export interface ModelScore {
  model: string;
  avg_score: number;
  avg_latency_ms: number;
  avg_tok_s: number | null;
  vram_mb: number | null;
  tasks: number;
}

export interface RunDetail extends RunSummary {
  results: ResultOut[];
  scores: ModelScore[];
}

export type RunEvent =
  | { type: "run_start"; run_id: number; suite: string; models: string[] }
  | { type: "model_start"; model: string }
  | { type: "task_start"; model: string; task_id: string }
  | {
      type: "task_done";
      model: string;
      task_id: string;
      score: number;
      latency_ms: number;
      tokens: number | null;
      tok_s: number | null;
    }
  | { type: "model_done"; model: string; avg_score: number; avg_tok_s: number | null; vram_mb: number | null }
  | { type: "error"; model: string; task_id: string; detail: string }
  | { type: "all_done"; run_id: number };
