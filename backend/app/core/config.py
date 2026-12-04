from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "Regional Health Database System (RHDS)"
    API_V1_PREFIX: str = "/api/v1"

    # Node identity: central | hospital
    NODE_ROLE: str = "central"
    HOSPITAL_CODE: str = "REGIONAL-CENTRAL"
    SYNC_CENTRAL_URL: str = "http://localhost:8000/api/v1"

    # Database (defaults to local SQLite fallback if DATABASE_URL not provided, PostgreSQL in production/CI)
    DATABASE_URL: str = "sqlite:///./rhds_local.db"

    # Security
    SECRET_KEY: str = "dev-secret-key-change-in-production-32-chars"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    SESSION_INACTIVITY_MINUTES: int = 30
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


settings = Settings()
