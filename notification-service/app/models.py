from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, JSON, Float, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base
import datetime

class AlertRule(Base):
    __tablename__ = "alert_rules"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True)
    description = Column(Text)
    condition_type = Column(String(50), nullable=False)  # threshold, anomaly, pattern
    metric_name = Column(String(100), nullable=False)
    condition = Column(JSON, nullable=False)  # JSON with condition parameters
    severity = Column(String(20), nullable=False)  # critical, warning, info
    is_active = Column(Boolean, default=True)
    enabled_channels = Column(JSON)  # List of channels: email, slack, webhook
    cooldown_minutes = Column(Integer, default=5)  # Minimum time between alerts
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

class Alert(Base):
    __tablename__ = "alerts"
    
    id = Column(Integer, primary_key=True, index=True)
    rule_id = Column(Integer, ForeignKey("alert_rules.id"), nullable=False)
    device_id = Column(Integer, nullable=False)
    device_ip = Column(String(45))
    metric_name = Column(String(100), nullable=False)
    metric_value = Column(Float)
    threshold_value = Column(Float)
    severity = Column(String(20), nullable=False)
    message = Column(Text, nullable=False)
    is_acknowledged = Column(Boolean, default=False)
    acknowledged_by = Column(String(100))
    acknowledged_at = Column(DateTime(timezone=True))
    resolved_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # Relationship
    rule = relationship("AlertRule")

class Notification(Base):
    __tablename__ = "notifications"
    
    id = Column(Integer, primary_key=True, index=True)
    alert_id = Column(Integer, ForeignKey("alerts.id"), nullable=False)
    channel = Column(String(50), nullable=False)  # email, slack, webhook
    recipient = Column(String(255))  # email address, channel name, webhook URL
    subject = Column(String(255))
    message = Column(Text, nullable=False)
    status = Column(String(20), default="pending")  # pending, sent, failed
    sent_at = Column(DateTime(timezone=True))
    error_message = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationship
    alert = relationship("Alert")

class NotificationTemplate(Base):
    __tablename__ = "notification_templates"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True)
    channel = Column(String(50), nullable=False)
    subject_template = Column(String(255))
    message_template = Column(Text, nullable=False)
    is_default = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

class NotificationChannel(Base):
    __tablename__ = "notification_channels"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True)
    channel_type = Column(String(50), nullable=False)  # email, slack, webhook
    config = Column(JSON, nullable=False)  # Channel-specific configuration
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())