# ModelBench — Backend

FastAPI service that runs deterministic evaluation suites against local Ollama
models. See the project root `README.md` / `README.es.md`.

```bash
uv venv && uv pip install -e ".[dev]"
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8078
uv run pytest
```
