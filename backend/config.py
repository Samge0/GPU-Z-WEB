# GPU-Z Web Monitor Configuration
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "GPU-Z Web Monitor"
    VERSION: str = "1.0.0"
    API_PREFIX: str = "/api/v1"
    HOST: str = "0.0.0.0"
    PORT: int = 18741

    # Polling settings
    DEFAULT_REFRESH_INTERVAL: int = 3000  # milliseconds
    MIN_REFRESH_INTERVAL: int = 1000
    MAX_REFRESH_INTERVAL: int = 30000

    # GPU monitoring
    ENABLE_CACHE: bool = True
    CACHE_TTL: float = 1.0

    # Database settings
    DATABASE_PATH: str = ".cache/gpu_monitor.db"
    DATA_RETENTION_DAYS: int = 30  # Days to retain historical data

    # Scheduler settings
    ENABLE_SCHEDULER: bool = True
    SCHEDULER_COLLECTION_INTERVAL: int = 3000  # milliseconds


settings = Settings()
