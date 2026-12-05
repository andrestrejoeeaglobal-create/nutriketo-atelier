import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent
env_path = PROJECT_ROOT / ".env"
load_dotenv(dotenv_path=env_path)


def _resolve_vault_dir() -> Path:
    raw = os.getenv("ATELIER_VAULT_DIR", "").strip()
    if raw:
        return Path(raw)
    return PROJECT_ROOT


def _resolve_in_vault(env_key: str, default_rel: str, vault_dir: Path) -> str:
    raw = os.getenv(env_key, "").strip()
    if not raw:
        return str(vault_dir / default_rel)
    p = Path(raw)
    if p.is_absolute():
        return str(p)
    return str(vault_dir / p)


DEFAULT_CORS_ALLOWED_ORIGINS: tuple[str, ...] = (
    "https://atelier.equipoenaccion.mx",
    "https://andrestrejoeeaglobal-create.github.io",
)


class Settings:
    PROJECT_ROOT: Path = PROJECT_ROOT
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
    VAULT_DIR: Path = _resolve_vault_dir()
    DATABASE_PATH: str = _resolve_in_vault("DATABASE_PATH", "nutriketo.db", VAULT_DIR)
    PANTRY_SSOT_PATH: str = _resolve_in_vault("PANTRY_SSOT_FILENAME", "pantry_live_state.json", VAULT_DIR)
    LIVE_SNAPSHOT_PATH: str = _resolve_in_vault("LIVE_SNAPSHOT_FILENAME", "live_inventory_state.json", VAULT_DIR)
    LOG_PATH: str = _resolve_in_vault("LOG_PATH", "logs/app.log", VAULT_DIR)
    HOST: str = os.getenv("HOST", "127.0.0.1")
    PORT: int = int(os.getenv("PORT", "8002"))
    CADDY_PORT: int = int(os.getenv("CADDY_PORT", "8402"))
    CHROME_LOCAL_SYNC_ENABLED: bool = os.getenv("CHROME_LOCAL_SYNC_ENABLED", "false").strip().lower() in ("1", "true", "yes")
    PUBLIC_ORIGIN: str = os.getenv("PUBLIC_ORIGIN", "").strip()
    CORS_ALLOWED_ORIGINS: str = os.getenv(
        "CORS_ALLOWED_ORIGINS",
        ",".join(DEFAULT_CORS_ALLOWED_ORIGINS),
    ).strip()

    @classmethod
    def get_cors_allowed_origins(cls) -> list[str]:
        raw_parts: list[str] = list(DEFAULT_CORS_ALLOWED_ORIGINS)
        for env_key in ("PUBLIC_ORIGIN", "CORS_ALLOWED_ORIGINS", "CORS_ORIGINS"):
            env_val = os.getenv(env_key, "").strip()
            if env_val:
                raw_parts.extend(env_val.split(","))
        seen: set[str] = set()
        origins: list[str] = []
        for item in raw_parts:
            normalized = item.strip().rstrip("/")
            if normalized and normalized != "*" and normalized not in seen:
                seen.add(normalized)
                origins.append(normalized)
        return origins

    @classmethod
    def get_vault_dir(cls) -> Path:
        raw = os.getenv("ATELIER_VAULT_DIR", "").strip()
        return Path(raw) if raw else cls.PROJECT_ROOT

    @classmethod
    def get_database_path(cls) -> str:
        vdir = cls.get_vault_dir()
        return _resolve_in_vault("DATABASE_PATH", "nutriketo.db", vdir)

    @classmethod
    def get_pantry_ssot_path(cls) -> Path:
        vdir = cls.get_vault_dir()
        return Path(_resolve_in_vault("PANTRY_SSOT_FILENAME", "pantry_live_state.json", vdir))

    @classmethod
    def get_live_snapshot_path(cls) -> Path:
        vdir = cls.get_vault_dir()
        return Path(_resolve_in_vault("LIVE_SNAPSHOT_FILENAME", "live_inventory_state.json", vdir))


settings = Settings()
