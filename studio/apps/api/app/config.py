from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    cors_origins: str = "http://localhost:3000"
    # SQLite local por defecto. En producción: postgresql://usuario:clave@host:5432/base
    database_url: str = "sqlite:///./data/inmopilot.db"

    # Acceso. El primer registro crea la organización dueña; después, solo si allow_signup es true.
    allow_signup: bool = False
    session_ttl_hours: int = 72
    # La sesión viaja en una cookie HttpOnly. Secure exige HTTPS (localhost también cuenta como seguro).
    cookie_secure: bool = True
    cookie_name: str = "sectora_session"

    # Dirección pública de Studio, para armar enlaces de recuperación de contraseña.
    public_app_url: str = "http://localhost:3000"
    password_reset_ttl_minutes: int = 60

    # Correo saliente (SMTP). Sin smtp_host no se envían correos: el equipo usa enlaces generados por un admin.
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    smtp_starttls: bool = True

    # Si se define, la API sirve la web compilada (mismo origen, sin CORS).
    web_dist_dir: str = ""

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

    @property
    def email_enabled(self) -> bool:
        return bool(self.smtp_host and self.smtp_from)


settings = Settings()
