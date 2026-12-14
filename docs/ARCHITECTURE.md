# Arquitectura — ModelBench

## Vista general

| Componente | Tecnología | Puerto | Rol |
|---|---|---|---|
| Frontend | React 19 + TypeScript + Vite | 5174 (dev) | Interfaz |
| Backend | Python + FastAPI + SQLite | 8078 (127.0.0.1) | API, ejecución, persistencia |
| Motor | Ollama (local o remoto de confianza) | 11434 | Ejecuta los modelos |

```
Navegador ──▶ Vite (5174) ──proxy /api──▶ FastAPI (8078) ──▶ Ollama (11434)
                                               └──▶ SQLite (data/modelbench.db)
```

## Backend

```
backend/app/
├── main.py         App FastAPI + CORS
├── config.py       Configuración (prefijo MODELBENCH_) + servidores
├── deps.py         Dependencias (DB, cliente Ollama, repositorio)
├── db.py           Esquema SQLite
├── schemas.py      Contratos Pydantic
├── ollama.py       Cliente async (chat, tags, ps, unload)
├── scoring.py      Comprobaciones deterministas (reutilizadas de LocalAI Studio)
├── suites.py       Definición de suites y tareas
├── runner.py       Ejecución secuencial + eventos SSE
├── repository.py   Persistencia de runs/results + cálculo de puntuaciones
└── routers/
    ├── system.py   /health, /servers, /models
    ├── suites.py   /suites, /suites/{key}
    └── runs.py     /runs (SSE), /runs/{id}, export
```

### Decisiones de diseño

- **Sin juez LLM.** Cada tarea define comprobaciones verificables
  (`scoring.py`): presencia de bloque de código, `def`/`return`, número exacto
  de líneas, idioma por marcadores, JSON válido con claves, resultado numérico.
  Es reproducible y honesto.
- **Suites en código.** Versionadas en git, revisables; no hay datos ocultos.
- **Ejecución secuencial con descarga.** Entre modelos se hace `keep_alive=0`
  para no agotar la VRAM (funciona en 4 GB).
- **Progreso por SSE.** Eventos `run_start`, `model_start`, `task_start`,
  `task_done`, `model_done`, `error`, `all_done`.
- **Métricas reales.** Latencia y tok/s desde los tiempos de Ollama; VRAM desde
  `/api/ps` (`size_vram`).
- **Seguridad.** Bind a `127.0.0.1`; sin exposición pública; remotos de confianza
  por red privada.

### Persistencia

Tablas `runs` y `results`. Las puntuaciones se calculan al leer (`compute_scores`),
no se almacenan, para que un cambio de criterio no deje datos incoherentes.

## Frontend

React + TypeScript estricto. Panel izquierdo: suite, modelos y parámetros.
Centro: progreso en vivo y resultados. Derecha: historial. Exportación a
Markdown/CSV/JSON.

## Pruebas

15 pruebas de backend totalmente offline con un cliente Ollama falso, que cubren
scoring, catálogo de suites, streaming de una ejecución, persistencia, errores y
exportación. El build del frontend ejecuta la verificación de tipos.

## Límites conocidos

- Las suites son pequeñas y deterministas; no cubren calidad abierta (para eso
  haría falta un juez, que se descartó a propósito).
- La calidad puede variar entre ejecuciones (documentado en los informes).
- Sin autenticación: app de un solo usuario en localhost.
