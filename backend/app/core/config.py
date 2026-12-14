from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration lue dans l'environnement, puis dans le .env de la racine."""

    model_config = SettingsConfigDict(env_file=("../.env", ".env"), extra="ignore")

    database_url: str
    db_pool_size: int = 5
    db_max_overflow: int = 5
    db_connect_timeout_seconds: int = 2
    # Toujours vrai en production (HTTPS) ; le développement en HTTP le désactive.
    cookie_secure: bool = True
    session_ttl_hours: int = 72
    # En dessous de cet âge, le compte est créé par un parent.
    adult_age: int = 18
    login_max_attempts: int = 5
    login_window_seconds: int = 900
    registrations_per_hour: int = 20
    # Assistant local (llama.cpp). Vide : désactivé, le reste de l'application fonctionne sans.
    ai_url: str = ""
    ai_timeout_seconds: int = 280
