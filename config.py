
import os
from pathlib import Path

# Project directory
BASE_DIR = Path(__file__).resolve().parent


class Config:
    # Security
    SECRET_KEY = os.getenv(
        "SECRET_KEY",
        "development-key-change-before-deployment"
    )

    # Database
    DATABASE_PATH = BASE_DIR / "database" / "nwaa_training.db"

    # Website
    SITE_NAME = "NWAA Training"
    SITE_VERSION = "1.0.0"

    # Session security
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
