from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql://lan_monitor:secure_password_123@postgres:5432/lan_monitoring"
    
    # RabbitMQ
    RABBITMQ_URL: str = "amqp://admin:secure_password_123@rabbitmq:5672/"
    
    # SNMP Configuration
    SNMP_COMMUNITY: str = "public"
    SNMP_TIMEOUT: int = 5
    SNMP_RETRIES: int = 3
    
    # Polling Configuration
    POLLING_INTERVAL: int = 60  # seconds
    BULK_POLL_SIZE: int = 10
    
    # Service Configuration
    SERVICE_HOST: str = "0.0.0.0"
    SERVICE_PORT: int = 8002
    ENVIRONMENT: str = "development"
    
    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings()