
# ==========================================
# NWAA TRAINING ACADEMY
# Main Configuration
# ==========================================

import os
import secrets

from pathlib import Path
from datetime import timedelta
from dotenv import load_dotenv


# ==========================================
# BASE DIRECTORY
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
INSTANCE_DIR = BASE_DIR / "instance"

INSTANCE_DIR.mkdir(parents=True, exist_ok=True)

load_dotenv(BASE_DIR / ".env")


# ==========================================
# CONFIGURATION HELPERS
# ==========================================

def get_bool(name, default=False):
    value = os.getenv(name)

    if value is None:
        return default

    return value.strip().lower() in (
        "true", "1", "yes", "on"
    )


def get_int(name, default):
    value = os.getenv(name)

    if not value:
        return default

    return int(value)


# ==========================================
# MAIN CONFIGURATION
# ==========================================

class Config:

    # --------------------------------------
    # WEBSITE INFORMATION
    # --------------------------------------

    APP_NAME = os.getenv(
        "APP_NAME",
        "NWAA Training Academy"
    )

    APP_ENV = os.getenv(
        "APP_ENV",
        "development"
    )

    WEBSITE_URL = os.getenv(
        "WEBSITE_URL",
        "http://127.0.0.1:5000"
    )

    PRODUCTION_URL = os.getenv(
        "PRODUCTION_URL",
        "https://nwaa-nrwp.co.uk"
    )

    DEBUG = get_bool("FLASK_DEBUG", False)

    # --------------------------------------
    # SECURITY CONFIGURATION
    # --------------------------------------

    SECRET_KEY = os.getenv("SECRET_KEY")

    if not SECRET_KEY:
        if APP_ENV == "production":
            raise RuntimeError(
                "SECRET_KEY must be configured in production."
            )

        SECRET_KEY = secrets.token_hex(32)

    SESSION_COOKIE_NAME = "nwaa_session"

    SESSION_COOKIE_HTTPONLY = True

    SESSION_COOKIE_SECURE = (
        APP_ENV == "production"
        or get_bool("SESSION_COOKIE_SECURE", False)
    )

    SESSION_COOKIE_SAMESITE = os.getenv(
        "SESSION_COOKIE_SAMESITE",
        "Lax"
    )

    PERMANENT_SESSION_LIFETIME = timedelta(
        minutes=get_int(
            "SESSION_LIFETIME_MINUTES",
            120
        )
    )

    SESSION_REFRESH_EACH_REQUEST = True

    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SECURE = SESSION_COOKIE_SECURE
    REMEMBER_COOKIE_SAMESITE = "Lax"

    # --------------------------------------
    # CSRF PROTECTION
    # --------------------------------------

    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = timedelta(hours=2)
    WTF_CSRF_SSL_STRICT = True

    # --------------------------------------
    # DATABASE CONFIGURATION
    # --------------------------------------

    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        "sqlite:///nwaa_training.db"
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True
    }

    # --------------------------------------
    # ACCOUNT MANAGEMENT
    # --------------------------------------

    REGISTRATION_ENABLED = get_bool(
        "REGISTRATION_ENABLED",
        False
    )

    REQUIRE_ACCOUNT_APPROVAL = get_bool(
        "REQUIRE_ACCOUNT_APPROVAL",
        True
    )

    ACTIVATION_LINK_EXPIRY_HOURS = get_int(
        "ACTIVATION_LINK_EXPIRY_HOURS",
        24
    )

    MAX_LOGIN_ATTEMPTS = get_int(
        "MAX_LOGIN_ATTEMPTS",
        5
    )

    LOGIN_COOLDOWN_MINUTES = get_int(
        "LOGIN_COOLDOWN_MINUTES",
        15
    )

    MIN_PASSWORD_LENGTH = get_int(
        "MIN_PASSWORD_LENGTH",
        12
    )

    # --------------------------------------
    # ACCOUNT ROLES
    # --------------------------------------

    ACCOUNT_ROLES = {
        "trainee": "HEMS Doctor Trainee",
        "qualified": "HEMS Doctor",
        "instructor": "Training Instructor",
        "admin": "Administrator",
        "owner": "Website Owner"
    }

    ACCOUNT_STATUSES = [
        "pending",
        "active",
        "suspended",
        "disabled"
    ]

    # --------------------------------------
    # GOOGLE SHEETS
    # --------------------------------------

    GOOGLE_SHEETS_ENABLED = get_bool(
        "GOOGLE_SHEETS_ENABLED",
        False
    )

    GOOGLE_CREDENTIALS_FILE = str(
        BASE_DIR / os.getenv(
            "GOOGLE_CREDENTIALS_FILE",
            "instance/credentials.json"
        )
    )

    GOOGLE_SPREADSHEET_ID = os.getenv(
        "GOOGLE_SPREADSHEET_ID",
        ""
    )

    GOOGLE_WORKSHEET_NAME = os.getenv(
        "GOOGLE_WORKSHEET_NAME",
        "Accounts"
    )

    # --------------------------------------
    # APPLICATION FORM
    # --------------------------------------

    APPLICATION_FORM_URL = os.getenv(
        "APPLICATION_FORM_URL",
        ""
    )

    # --------------------------------------
    # GOOGLE SLIDES
    # --------------------------------------

    GOOGLE_SLIDES_ENABLED = get_bool(
        "GOOGLE_SLIDES_ENABLED",
        True
    )

    GOOGLE_SLIDES_ID = os.getenv(
        "GOOGLE_SLIDES_ID",
        ""
    )

    # --------------------------------------
    # TRAINING CONFIGURATION
    # --------------------------------------

    COURSE_NAME = os.getenv(
        "COURSE_NAME",
        "HEMS Doctor"
    )

    TOTAL_MODULES = get_int(
        "TOTAL_MODULES",
        11
    )

    MODULE_PASS_MARK = get_int(
        "MODULE_PASS_MARK",
        80
    )

    MODULE_QUESTION_COUNT = get_int(
        "MODULE_QUESTION_COUNT",
        10
    )

    ALLOW_MODULE_RETAKES = get_bool(
        "ALLOW_MODULE_RETAKES",
        True
    )

    AUTO_SAVE_PROGRESS = get_bool(
        "AUTO_SAVE_PROGRESS",
        True
    )

    # --------------------------------------
    # TRAINING MODULES
    # --------------------------------------

    MODULE_NAMES = {
        1: "Airway Management",
        2: "Breathing and Ventilation",
        3: "Circulation and Haemodynamics",
        4: "Advanced Cardiology",
        5: "Cardiac Arrest Management",
        6: "Neurological Emergencies",
        7: "Major Trauma",
        8: "Specialist HEMS Concepts",
        9: "Critical Illness",
        10: "Advanced Pharmacology",
        11: "HEMS Operations"
    }

    # --------------------------------------
    # FINAL ASSESSMENT
    # --------------------------------------

    FINAL_ASSESSMENT_PASS_MARK = get_int(
        "FINAL_ASSESSMENT_PASS_MARK",
        80
    )

    AUTO_MARK_OBJECTIVE_QUESTIONS = get_bool(
        "AUTO_MARK_OBJECTIVE_QUESTIONS",
        True
    )

    MANUAL_MARK_SCENARIOS = get_bool(
        "MANUAL_MARK_SCENARIOS",
        True
    )

    ALLOW_ASSESSMENT_RETAKES = get_bool(
        "ALLOW_ASSESSMENT_RETAKES",
        True
    )

    PRACTICAL_ASSESSMENT_EXTERNAL = get_bool(
        "PRACTICAL_ASSESSMENT_EXTERNAL",
        True
    )

    ALLOW_QUALIFIED_REFERENCE_ACCESS = get_bool(
        "ALLOW_QUALIFIED_REFERENCE_ACCESS",
        True
    )

    # --------------------------------------
    # ASSESSMENT STATUSES
    # --------------------------------------

    ASSESSMENT_STATUSES = {
        "locked": "Locked",
        "available": "Available",
        "in_progress": "In Progress",
        "submitted": "Awaiting Marking",
        "under_review": "Under Review",
        "failed": "Resit Required",
        "passed": "Theory Passed",
        "awaiting_practical": "Awaiting Practical",
        "qualified": "Course Complete"
    }

    # --------------------------------------
    # EMAIL CONFIGURATION
    # --------------------------------------

    MAIL_ENABLED = get_bool(
        "MAIL_ENABLED",
        False
    )

    MAIL_SERVER = os.getenv("MAIL_SERVER", "")
    MAIL_PORT = get_int("MAIL_PORT", 587)
    MAIL_USE_TLS = get_bool("MAIL_USE_TLS", True)
    MAIL_USE_SSL = False

    MAIL_USERNAME = os.getenv("MAIL_USERNAME", "")
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD", "")

    MAIL_DEFAULT_SENDER = os.getenv(
        "MAIL_DEFAULT_SENDER",
        ""
    )

    ASSESSMENT_NOTIFICATION_EMAIL = os.getenv(
        "ASSESSMENT_NOTIFICATION_EMAIL",
        ""
    )

    # --------------------------------------
    # DISCORD CONFIGURATION
    # --------------------------------------

    DISCORD_INVITE_URL = os.getenv(
        "DISCORD_INVITE_URL",
        ""
    )

    DISCORD_WEBHOOK_URL = os.getenv(
        "DISCORD_WEBHOOK_URL",
        ""
    )

    DISCORD_NOTIFICATIONS_ENABLED = get_bool(
        "DISCORD_NOTIFICATIONS_ENABLED",
        False
    )

    # --------------------------------------
    # FILE MANAGEMENT
    # --------------------------------------

    MAX_CONTENT_LENGTH = (
        get_int("MAX_UPLOAD_SIZE_MB", 10)
        * 1024
        * 1024
    )

    UPLOAD_FOLDER = str(
        INSTANCE_DIR / "uploads"
    )

    ALLOWED_EXTENSIONS = {
        "csv",
        "xlsx"
    }

    MODULE_DATA_FILE = str(
        BASE_DIR / "data" / "modules.json"
    )

    QUESTION_DATA_FILE = str(
        BASE_DIR / "data" / "questions.json"
    )

    # --------------------------------------
    # MAINTENANCE
    # --------------------------------------

    MAINTENANCE_MODE = get_bool(
        "MAINTENANCE_MODE",
        False
    )

    # --------------------------------------
    # ROLEPLAY INFORMATION
    # --------------------------------------

    ROLEPLAY_ONLY = True

    COMMUNITY_NAME = os.getenv(
        "COMMUNITY_NAME",
        "NORTHWEST Merseyside RP"
    )

    DISCLAIMER = (
        "This website is an independent roleplay training "
        "platform created exclusively for NORTHWEST "
        "Merseyside RP. It is not affiliated with any "
        "real-world ambulance service, NHS organisation "
        "or air ambulance charity. Training completed "
        "through this platform does not constitute a "
        "recognised medical qualification or authorise "
        "real-world clinical practice."
    )


# ==========================================
# DEVELOPMENT CONFIGURATION
# ==========================================

class DevelopmentConfig(Config):

    DEBUG = get_bool("FLASK_DEBUG", False)
    TESTING = False


# ==========================================
# PRODUCTION CONFIGURATION
# ==========================================

class ProductionConfig(Config):

    DEBUG = False
    TESTING = False

    SESSION_COOKIE_SECURE = True
    REMEMBER_COOKIE_SECURE = True

    WEBSITE_URL = Config.PRODUCTION_URL


# ==========================================
# TESTING CONFIGURATION
# ==========================================

class TestingConfig(Config):

    TESTING = True
    DEBUG = False

    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


# ==========================================
# CONFIGURATION SELECTOR
# ==========================================

config = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig
}
