import os
from dataclasses import dataclass
from pathlib import Path
import yaml


@dataclass(frozen=True)
class Settings:
    project_root: Path
    redis_host: str
    redis_port: int
    redis_db: int
    ollama_host: str
    ollama_model: str


def _load_yaml_config() -> dict:
    config_path = Path(os.getenv("AGENT_MEMORY_CONFIG", "config.local"))
    if not config_path.exists():
        raise RuntimeError(f"Config file not found: {config_path}")
    try:
        with config_path.open("r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    except Exception:
        raise RuntimeError(f"Failed to load config file: {config_path}")


def _require(config: dict, key: str) -> str:
    if key not in config or config[key] is None or str(config[key]).strip() == "":
        raise RuntimeError(f"Missing required config key: {key}")
    return str(config[key])


def load_settings() -> Settings:
    config = _load_yaml_config()
    project_root = Path(os.getenv("PROJECT_ROOT", _require(config, "project_root")))
    return Settings(
        project_root=project_root,
        redis_host=os.getenv("REDIS_HOST", _require(config, "redis_host")),
        redis_port=int(os.getenv("REDIS_PORT", _require(config, "redis_port"))),
        redis_db=int(os.getenv("REDIS_DB", _require(config, "redis_db"))),
        ollama_host=os.getenv("OLLAMA_HOST", _require(config, "ollama_host")),
        ollama_model=os.getenv("OLLAMA_MODEL", _require(config, "ollama_model")),
    )


settings = load_settings()
