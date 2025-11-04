from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # Service URLs
    AUTH_SERVICE_URL: str = "http://auth-service:8001"
    METRICS_SERVICE_URL: str = "http://metrics-service:8002"
    NOTIFICATION_SERVICE_URL: str = "http://notification-service:8003"
    STORAGE_SERVICE_URL: str = "http://storage-service:8004"
    
    # JWT Configuration
    JWT_SECRET: str = "your-default-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION: int = 3600  # 1 hour
    
    # Gateway Configuration
    GATEWAY_HOST: str = "0.0.0.0"
    GATEWAY_PORT: int = 8000
    ENVIRONMENT: str = "development"
    
    # Request timeouts
    REQUEST_TIMEOUT: float = 30.0
    
    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings()