# ModelBench

A **local, reproducible evaluation bench** for LLMs running on
[Ollama](https://ollama.com). Run a suite of deterministic tasks against several
models **sequentially**, score quality with verifiable checks, and compare
latency, tokens/second and VRAM — all on your own machine, with no cloud calls.

> Independent project by **Daniela Frías** — Software & AI Engineering Lab.
> See [`../../ROADMAP.md`](../../ROADMAP.md) and the audit in
> [`../../BOBBY-ECOSYSTEM-AUDIT.md`](../../BOBBY-ECOSYSTEM-AUDIT.md) (ModelBench
> reuses the model-selection criteria documented in the Bobby ecosystem).

![ModelBench results](docs/screenshot-results.png)

## Why deterministic scoring?

No LLM judge. Every task scores with **verifiable checks** (does the code block
exist? is the JSON valid? is the answer the right number?) so results are
reproducible and honest. The methodology is documented in the run report.

## Features

- **Suites** — `core`, `reasoning` and `code`, defined in code (reviewable in git).
- **Sequential runs** — each model is unloaded before the next (low-VRAM friendly).
- **Real metrics** — latency, tokens, tokens/second from Ollama; VRAM from `/api/ps`.
- **Deterministic quality scores** — per task and averaged per model.
- **Persistence** — runs and results stored in SQLite; browse the history.
- **Export** — Markdown, CSV and JSON per run.
- **Local & trusted remote Ollama** — same configuration model as LocalAI Studio.

## Architecture

```
Browser ──▶ Vite (5174) ──proxy /api──▶ FastAPI (8078) ──▶ Ollama (11434)
                                             │
                                             └──▶ SQLite (data/modelbench.db)
```

- Backend binds to **127.0.0.1 only** and is never exposed publicly.
- Full details: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Requirements

- **Python 3.11+** and [`uv`](https://docs.astral.sh/uv/).
- **Node.js 18+** and npm.
- **Ollama** running locally with at least one model installed.

## Installation

```bash
# Backend
cd backend
uv venv
uv pip install -e ".[dev]"
uv run uvicorn app.main:app --host 127.0.0.1 --port 8078

# Frontend (second terminal)
cd frontend
npm install
npm run dev        # http://127.0.0.1:5174
```

## Usage

1. Pick a suite and one or more models.
2. Tune temperature / context and whether to unload between models.
3. Run the evaluation and watch per-task progress.
4. Read the scores, latency, tokens/second and VRAM; export the run.

### API (local)

| Method | Path | Description |
|---|---|---|
| GET | `/api/health` | Service and Ollama status |
| GET | `/api/servers` | Local + trusted remote Ollama endpoints |
| GET | `/api/models` | Installed models |
| GET | `/api/suites` · `/api/suites/{key}` | Suite catalogue |
| POST | `/api/runs` | Start a run (SSE progress) |
| GET | `/api/runs` · `/api/runs/{id}` | List / read runs |
| DELETE | `/api/runs/{id}` | Delete a run |
| GET | `/api/runs/{id}/export?format=md\|csv\|json` | Export |

Interactive docs at <http://127.0.0.1:8078/docs>.

## Tests

```bash
cd backend
uv run pytest -q          # 15 tests, fully offline (Ollama is faked)
uv run ruff check app tests

cd frontend
npm run build             # type-check + production build
```

## Example result (GTX 1650, 4 GB)

`core` suite, `temperature=0.2`, `think=false`, sequential with unload:

| Model | Avg score | Avg latency (ms) | Avg tok/s | VRAM (MB) |
|---|---|---|---|---|
| `llama3.2:3b` | 1.000 | 1634 | 69.85 | 2561 |
| `qwen3.5:4b-q4_K_M` | 1.000 | 5185 | 16.51 | 2242 |

Both solved every task; the smaller model is ~4× faster. See LocalAI Studio's
[`docs/COMPARISONS.md`](https://github.com/Puchikboom/localai-studio/blob/main/docs/COMPARISONS.md)
for a fuller write-up.

## License

MIT — see [`LICENSE`](LICENSE). No model weights are bundled or downloaded
automatically.

---

Versión en español: [`README.es.md`](README.es.md).
