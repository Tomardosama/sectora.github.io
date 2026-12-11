from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    cors_origins: str = "http://localhost:3000"
    database_url: str = "sqlite:///./data/inmopilot.db"

    # Acceso. El primer registro crea la organización dueña; después, solo si allow_signup es true.
    allow_signup: bool = False
    session_ttl_hours: int = 72

    # Motor de agentes (engine). Si engine define ENGINE_API_KEY, Studio debe enviar la misma clave.
    engine_url: str = "http://127.0.0.1:8001"
    engine_api_key: str = ""
    engine_timeout_seconds: float = 60.0

    meta_api_version: str = "v27.0"
    meta_access_token: str = ""
    meta_ad_account_id: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()
