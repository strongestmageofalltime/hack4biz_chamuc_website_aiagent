from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    database_url: str = ""
    cookie_secure: bool = False
    session_hours: int = 8
    login_max_failures: int = 5
    login_lock_minutes: int = 15
    home_bank: str = "VPBank"
    max_upload_bytes: int = 5 * 1024 * 1024
    max_rows: int = 5000
    ai_base_url: str = "https://dashscope-intl.aliyuncs.com/compatible-mode/v1"
    ai_model: str = "qwen-plus"
    ai_api_key: SecretStr = SecretStr("")
    ai_timeout_seconds: float = 20
    ai_max_tokens: int = 800
    ai_max_tool_calls: int = 4

    @property
    def db_url(self) -> str:
        if self.database_url:
            return self.database_url
        (ROOT / "var").mkdir(exist_ok=True)
        return f"sqlite:///{(ROOT / 'var' / 'capitalflow.db').as_posix()}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
