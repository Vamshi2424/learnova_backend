import os
from pathlib import Path
from urllib.parse import quote_plus
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
load_dotenv(PROJECT_DIR / '.env')

ENVIRONMENT = os.getenv('FLASK_ENV', 'development').lower()
LOCAL_SECRET = 'local-development-secret-only-change-me-please'
LOCAL_JWT_SECRET = 'local-development-jwt-secret-only-change-me-please'


def required_secret(name, local_value):
    value = os.getenv(name, '').strip()
    if ENVIRONMENT != 'development' and (not value or value.startswith('replace-with') or value == local_value):
        raise RuntimeError(f'{name} must be configured with a unique non-placeholder value outside development.')
    return value or local_value


def database_uri():
    configured = os.getenv('DATABASE_URL', '').strip()
    if configured:
        if configured.startswith('postgres://'):
            return configured.replace('postgres://', 'postgresql://', 1)
        if configured.startswith('mysql://'):
            return configured.replace('mysql://', 'mysql+pymysql://', 1)
        if configured.startswith('sqlite:///'):
            raw_path = configured.removeprefix('sqlite:///')
            path = Path(raw_path)
            if not path.is_absolute():
                path = (PROJECT_DIR / path).resolve()
            return f"sqlite:///{path}"
        return configured

    dialect = os.getenv('DB_DIALECT', 'sqlite').strip().lower()
    if dialect in ('mysql', 'mysql+pymysql') or os.getenv('MYSQL_HOST'):
        user = quote_plus(os.getenv('MYSQL_USER', 'root'))
        password = quote_plus(os.getenv('MYSQL_PASSWORD', ''))
        host = os.getenv('MYSQL_HOST', '127.0.0.1')
        port = os.getenv('MYSQL_PORT', '3306')
        database = os.getenv('MYSQL_DATABASE', 'student_lms')
        return f"mysql+pymysql://{user}:{password}@{host}:{port}/{database}?charset=utf8mb4"

    return f"sqlite:///{BASE_DIR / 'database.db'}"


class Config:
    SECRET_KEY = required_secret('SECRET_KEY', LOCAL_SECRET)
    JWT_SECRET_KEY = required_secret('JWT_SECRET_KEY', LOCAL_JWT_SECRET)
    SQLALCHEMY_DATABASE_URI = database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JSON_SORT_KEYS = False
    CORS_HEADERS = 'Content-Type'
    CORS_ORIGINS = [origin.strip() for origin in os.getenv('CORS_ORIGINS', 'http://localhost:5173,http://127.0.0.1:5173').split(',') if origin.strip()]
    AI_PROVIDER = os.getenv('AI_PROVIDER', 'gemini' if os.getenv('AI_API_KEY', '').strip() else 'mock').strip().lower()
    AI_API_KEY = os.getenv('AI_API_KEY', '').strip()
    AI_MODEL = os.getenv('AI_MODEL', 'gemini-3.5-flash-lite').strip()
