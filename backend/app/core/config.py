from typing import Literal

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
    # Salles de visio créées automatiquement pour les séances en ligne (Jitsi). Une instance
    # hébergée par vos soins se règle ici : MEETING_BASE_URL=https://visio.exemple.tn
    meeting_base_url: str = "https://meet.jit.si"
    # Jitsi hébergé par vos soins avec authentification par jeton : identifiant et secret communs
    # (JWT_APP_ID / JWT_APP_SECRET de Jitsi). Sans secret, les liens restent ouverts à tous.
    jitsi_jwt_app_id: str = "edunova"
    jitsi_jwt_secret: str = ""
    jitsi_xmpp_domain: str = "meet.jitsi"
    # Enregistrements des séances de classe : dossier (volume) et jeton de l'enregistreur Jibri.
    # Sans jeton, la réception des enregistrements reste fermée.
    recordings_dir: str = "/data/recordings"
    recording_token: str = ""
    # En dessous de cet âge, le compte est créé par un parent.
    adult_age: int = 18
    login_max_attempts: int = 5
    login_window_seconds: int = 900
    registrations_per_hour: int = 20
    # Assistant local (llama.cpp). Vide : désactivé, le reste de l'application fonctionne sans.
    ai_url: str = ""
    ai_timeout_seconds: int = 280
    # E-mails (mot de passe oublié). Sans serveur, expéditeur ou adresse publique : désactivé.
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_security: Literal["starttls", "ssl", "none"] = "starttls"
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    # Base des liens envoyés : jamais déduite de la requête.
    public_url: str = ""
