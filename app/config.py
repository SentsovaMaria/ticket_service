from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Настройки приложения."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8"
    )
    
    HOST: str = "0.0.0.0"
    PORT: int = 8080
    
    DATABASE_URL: str
        
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # Время бездействия в тикете (в часах), после которого он считается устаревшим и закрывается
    TICKET_CLOSE_AFTER_HOURS: int = 24
    
    # Интервал запуска воркера (в секундах).
    TICKET_CLEANUP_INTERVAL_SECONDS: int = 36000

settings = Settings()