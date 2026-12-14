# ModelBench

**Banco de pruebas local y reproducible** para modelos LLM que corren en
[Ollama](https://ollama.com). Ejecuta una suite de tareas deterministas contra
varios modelos **en secuencia**, puntúa la calidad con comprobaciones
verificables y compara latencia, tokens/segundo y VRAM — todo en tu máquina, sin
llamadas a la nube.

> Proyecto independiente de **Daniela Frías** — Software & AI Engineering Lab.
> Ver [`../../ROADMAP.md`](../../ROADMAP.md) y la auditoría en
> [`../../BOBBY-ECOSYSTEM-AUDIT.md`](../../BOBBY-ECOSYSTEM-AUDIT.md) (ModelBench
> reutiliza los criterios de selección de modelos del ecosistema Bobby).

![Resultados de ModelBench](docs/screenshot-results.png)

## ¿Por qué puntuación determinista?

Sin juez LLM. Cada tarea se puntúa con **comprobaciones verificables** (¿existe el
bloque de código?, ¿el JSON es válido?, ¿el número es correcto?), de modo que los
resultados son reproducibles y honestos. La metodología se documenta en el informe.

## Funcionalidades

- **Suites** — `core`, `reasoning` y `code`, definidas en código (revisables en git).
- **Ejecución secuencial** — cada modelo se descarga antes del siguiente (ideal para poca VRAM).
- **Métricas reales** — latencia, tokens y tokens/segundo de Ollama; VRAM desde `/api/ps`.
- **Puntuación determinista** — por tarea y media por modelo.
- **Persistencia** — ejecuciones y resultados en SQLite; historial navegable.
- **Exportación** — Markdown, CSV y JSON por ejecución.
- **Ollama local y remoto de confianza** — mismo modelo de configuración que LocalAI Studio.

## Arquitectura

```
Navegador ──▶ Vite (5174) ──proxy /api──▶ FastAPI (8078) ──▶ Ollama (11434)
                                               │
                                               └──▶ SQLite (data/modelbench.db)
```

- El backend escucha **solo en 127.0.0.1** y nunca se expone públicamente.
- Detalle: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Requisitos

- **Python 3.11+** y [`uv`](https://docs.astral.sh/uv/).
- **Node.js 18+** y npm.
- **Ollama** corriendo localmente con al menos un modelo instalado.

## Instalación

```bash
# Backend
cd backend
uv venv
uv pip install -e ".[dev]"
uv run uvicorn app.main:app --host 127.0.0.1 --port 8078

# Frontend (segunda terminal)
cd frontend
npm install
npm run dev        # http://127.0.0.1:5174
```

## Uso

1. Elige una suite y uno o más modelos.
2. Ajusta temperatura/contexto y si descargar el modelo entre ejecuciones.
3. Ejecuta la evaluación y observa el progreso por tarea.
4. Lee puntuaciones, latencia, tokens/segundo y VRAM; exporta la ejecución.

### API (local)

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/health` | Estado del servicio y de Ollama |
| GET | `/api/servers` | Endpoints de Ollama local + remotos de confianza |
| GET | `/api/models` | Modelos instalados |
| GET | `/api/suites` · `/api/suites/{key}` | Catálogo de suites |
| POST | `/api/runs` | Iniciar ejecución (progreso SSE) |
| GET | `/api/runs` · `/api/runs/{id}` | Listar / leer ejecuciones |
| DELETE | `/api/runs/{id}` | Eliminar una ejecución |
| GET | `/api/runs/{id}/export?format=md\|csv\|json` | Exportar |

Documentación interactiva en <http://127.0.0.1:8078/docs>.

## Pruebas

```bash
cd backend
uv run pytest -q          # 15 pruebas, totalmente offline (Ollama simulado)
uv run ruff check app tests

cd frontend
npm run build             # tipos + build de producción
```

## Resultado de ejemplo (GTX 1650, 4 GB)

Suite `core`, `temperature=0.2`, `think=false`, secuencial con descarga:

| Modelo | Score medio | Latencia media (ms) | tok/s medio | VRAM (MB) |
|---|---|---|---|---|
| `llama3.2:3b` | 1.000 | 1634 | 69.85 | 2561 |
| `qwen3.5:4b-q4_K_M` | 1.000 | 5185 | 16.51 | 2242 |

Ambos resolvieron todas las tareas; el modelo pequeño es ~4× más rápido.

## Licencia

MIT — ver [`LICENSE`](LICENSE). No se incluyen pesos de modelos ni se descargan
automáticamente.

---

English version: [`README.md`](README.md).
