import os
class Settings:
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./mplads.db")
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-me-please-use-32+chars-secret")
    TOKEN_MINUTES = int(os.getenv("TOKEN_MINUTES", "480"))
    SEED_DEMO_USERS = os.getenv("SEED_DEMO_USERS", "true").lower() == "true"
    DEMO_PASSWORD = os.getenv("DEMO_PASSWORD", "ChangeMe!123")
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
    MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "25"))
    AS_OF = os.getenv("AS_OF_DATE", "2026-03-31")  # reference date for analytics (simulated world)
settings = Settings()
