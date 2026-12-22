import os, secrets
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()
env = os.getenv


class Config:
    SECRET_KEY = env("SECRET_KEY") or secrets.token_hex(32)
    WEBSITE_URL = env("WEBSITE_URL", "http://127.0.0.1:5000").rstrip("/")
    APPLICATION_FORM_URL = env("APPLICATION_FORM_URL", "")
    SQLALCHEMY_DATABASE_URI = "sqlite:///nwaa_training.db"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = timedelta(
        minutes=int(env("SESSION_LIFETIME_MINUTES", "120"))
    )
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024
    MAX_FORM_PARTS = 1000
    RATELIMIT_STORAGE_URI = "memory://"
    MAIL_ENABLED = env("MAIL_ENABLED", "false").lower() == "true"
    MAIL_USE_TLS = True
    MAIL_SERVER = env("MAIL_SERVER")
    MAIL_PORT = int(env("MAIL_PORT", "587"))
    MAIL_USERNAME = env("MAIL_USERNAME")
    MAIL_PASSWORD = env("MAIL_PASSWORD")
    MAIL_DEFAULT_SENDER = env("MAIL_DEFAULT_SENDER")
    ASSESSMENT_NOTIFICATION_EMAIL = env("ASSESSMENT_NOTIFICATION_EMAIL")
    AI_URL = env("AI_URL")
    AI_KEY = env("AI_KEY")
    AI_MODEL = env("AI_MODEL")
    MODULE_PASS_MARK = FINAL_ASSESSMENT_PASS_MARK = 80
    MODULE_QUESTION_COUNT = 10
    MIN_PASSWORD_LENGTH = 12
    ACTIVATION_LINK_EXPIRY_HOURS = 24
    MAX_LOGIN_ATTEMPTS = 5
    LOGIN_COOLDOWN_MINUTES = 15
    ALLOW_MODULE_RETAKES = ALLOW_ASSESSMENT_RETAKES = (
        ALLOW_QUALIFIED_REFERENCE_ACCESS
    ) = True


class DevelopmentConfig(Config):
    pass


class ProductionConfig(Config):
    SESSION_COOKIE_SECURE = True
    SECRET_KEY = env("SECRET_KEY")


class TestingConfig(Config):
    TESTING = True
    RATELIMIT_ENABLED = False
    MAIL_ENABLED = False
    AI_KEY = None
    SQLALCHEMY_DATABASE_URI = "sqlite:///test.db"


config = dict(
    development=DevelopmentConfig, production=ProductionConfig, testing=TestingConfig
)
