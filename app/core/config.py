from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    anthropic_api_key: str = ""
    openai_api_key: str = ""
    groq_api_key: str = ""
    telegram_bot_token: str = ""

    default_llm_provider: str = "groq"
    default_model: str = "llama-3.3-70b-versatile"

    database_url: str = "sqlite+aiosqlite:///./data/platform.db"
    chroma_path: str = "./data/chroma"

    app_name: str = "AI Bot Platform"
    secret_key: str = "changeme"


settings = Settings()
