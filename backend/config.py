import os
from pathlib import Path
from datetime import timedelta
from dotenv import load_dotenv


# Carga el .env local sin sobrescribir variables del entorno.
load_dotenv(Path(__file__).resolve().parents[1] / ".env")


class Config:
    DATABASE_URL = os.getenv("DATABASE_URL")
    SECRET_KEY = os.getenv("SECRET_KEY")

    # Seguridad de cookies
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = (
        os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"
    )

    # Duracion de las sesiones
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    SESSION_REFRESH_EACH_REQUEST = False

    # Limite de solicitudes: 64 KB
    MAX_CONTENT_LENGTH = 64 * 1024