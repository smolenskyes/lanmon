from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql://lan_monitor:secure_password_123@postgres:5432/lan_monitoring"
    
    # RabbitMQ
    RABBITMQ_URL: str = "amqp://admin:secure_password_123@rabbitmq:5672/"
    
    # Storage Configuration
    RETENTION_DAYS_RAW: int = 30
    RETENTION_DAYS_AGGREGATED: int = 365
    AGGREGATION_INTERVAL: str = "1 hour"
    
    # Service Configuration
    SERVICE_HOST: str = "0.0.0.0"
    SERVICE_PORT: int = 8004
    ENVIRONMENT: str = "development"
    
    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings()