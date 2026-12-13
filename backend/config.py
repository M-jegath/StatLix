from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "FinDoc AI Backend"
    app_version: str = "0.3.0"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,https://stat-lix.vercel.app"
    upload_dir: Path = Path(__file__).resolve().parent / "uploads"
    max_file_size_bytes: int = 20 * 1024 * 1024  # 20 MB
    database_url: str = "sqlite:///./findoc.db"
    groq_api_key: str = ""
    groq_api_url: str = "https://api.groq.com/openai/v1/chat/completions"
    groq_model: str = "openai/gpt-oss-20b"
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_pass: str = ""

    class Config:
        env_file = (".env", "../.env")
        extra = "ignore"


settings = Settings()
settings.upload_dir.mkdir(parents=True, exist_ok=True)
