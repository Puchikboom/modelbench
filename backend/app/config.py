"""ModelBench configuration (env prefix ``MODELBENCH_``)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BACKEND_DIR / "data" / "modelbench.db"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="MODELBENCH_", env_file=".env", extra="ignore")

    host: str = "127.0.0.1"
    port: int = 8078
    allowed_origins: list[str] = ["http://localhost:5174", "http://127.0.0.1:5174"]

    ollama_url: str = "http://127.0.0.1:11434"
    ollama_remote_urls: list[str] = []
    ollama_timeout: float = 600.0
    ollama_connect_timeout: float = 5.0

    db_path: Path = DEFAULT_DB_PATH

    # Default generation parameters for fair, comparable runs.
    temperature: float = 0.2
    top_p: float = 0.9
    num_ctx: int = 4096
    think: bool = False

    def servers(self) -> list[dict[str, str]]:
        out = [{"name": "Local", "url": self.ollama_url.rstrip("/"), "kind": "local"}]
        for i, url in enumerate(self.ollama_remote_urls, start=1):
            out.append({"name": f"Remote {i}", "url": url.rstrip("/"), "kind": "remote"})
        return out


@lru_cache
def get_settings() -> Settings:
    return Settings()
