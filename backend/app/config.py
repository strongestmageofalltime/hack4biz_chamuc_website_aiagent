from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    database_url: str = ""
    cookie_secure: bool = False
    # HSTS áp cho cả tên miền con: chỉ bật khi web có tên miền riêng, không bật khi nằm dưới tên miền chung của ngân hàng
    hsts_subdomains: bool = False
    session_hours: int = 8
    login_max_failures: int = 5
    login_lock_minutes: int = 15
    home_bank: str = "VPBank"
    # RM kiêm người duyệt. False: bản tư vấn phải do một RM khác (hoặc người duyệt) duyệt.
    allow_self_review: bool = False
    max_upload_bytes: int = 5 * 1024 * 1024
    max_rows: int = 5000
    ai_base_url: str = "https://dashscope-intl.aliyuncs.com/compatible-mode/v1"
    ai_model: str = "qwen-plus"
    ai_api_key: SecretStr = SecretStr("")
    ai_timeout_seconds: float = 20
    ai_max_tokens: int = 800
    ai_max_tool_calls: int = 4
    # Địa chỉ web mà người dùng mở, dùng để tạo đường dẫn trong email và địa chỉ quay về của Google.
    public_base_url: str = "http://127.0.0.1:8000"
    # Đăng nhập bằng Google (OAuth 2.0). Để trống thì ẩn nút Google.
    google_client_id: str = ""
    google_client_secret: SecretStr = SecretStr("")
    # Gửi email qua SMTP. Để trống SMTP_HOST thì thư chỉ nằm trong hộp thư đi để quản trị viên xem.
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: SecretStr = SecretStr("")
    smtp_from: str = ""
    smtp_starttls: bool = True
    smtp_timeout_seconds: float = 15
    reset_token_minutes: int = 30

    @property
    def secure_cookies(self) -> bool:
        """Chạy sau HTTPS (PUBLIC_BASE_URL bắt đầu bằng https://) thì cookie luôn có cờ Secure, kể cả khi quên đặt COOKIE_SECURE."""
        return self.cookie_secure or self.public_base_url.lower().startswith("https://")

    @property
    def google_enabled(self) -> bool:
        return bool(self.google_client_id and self.google_client_secret.get_secret_value())

    @property
    def smtp_enabled(self) -> bool:
        return bool(self.smtp_host and self.smtp_from)

    @property
    def db_url(self) -> str:
        if self.database_url:
            return self.database_url
        (ROOT / "var").mkdir(exist_ok=True)
        return f"sqlite:///{(ROOT / 'var' / 'capitalflow.db').as_posix()}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
