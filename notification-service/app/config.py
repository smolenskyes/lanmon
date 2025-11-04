from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql://lan_monitor:secure_password_123@postgres:5432/lan_monitoring"
    
    # RabbitMQ
    RABBITMQ_URL: str = "amqp://admin:secure_password_123@rabbitmq:5672/"
    
    # SMTP Configuration
    SMTP_SERVER: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USERNAME: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    SMTP_USE_TLS: bool = True
    
    # Slack Configuration
    SLACK_BOT_TOKEN: Optional[str] = None
    SLACK_CHANNEL: str = "#network-alerts"
    
    # Webhook Configuration
    WEBHOOK_URL: Optional[str] = None
    
    # Service Configuration
    SERVICE_HOST: str = "0.0.0.0"
    SERVICE_PORT: int = 8003
    ENVIRONMENT: str = "development"
    
    # Rule Engine Configuration
    RULE_EVALUATION_INTERVAL: int = 60  # seconds
    
    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings()