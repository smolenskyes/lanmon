from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, JSON, Float, BigInteger
from sqlalchemy.sql import func, text
from sqlalchemy.dialects.postgresql import JSONB
from app.database import Base
import datetime

class Device(Base):
    __tablename__ = "devices"
    
    id = Column(Integer, primary_key=True, index=True)
    ip_address = Column(String(45), unique=True, index=True, nullable=False)
    hostname = Column(String(255))
    device_type = Column(String(50))
    vendor = Column(String(50))
    model = Column(String(100))
    snmp_community = Column(String(100), default="public")
    snmp_version = Column(String(10), default="2c")
    is_active = Column(Boolean, default=True)
    polling_interval = Column(Integer, default=60)
    last_polled = Column(DateTime(timezone=True))
    last_seen = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

class DeviceMetric(Base):
    __tablename__ = "device_metrics"
    
    id = Column(BigInteger, primary_key=True, index=True)
    device_id = Column(Integer, nullable=False, index=True)
    metric_name = Column(String(100), nullable=False, index=True)
    metric_value = Column(Float, nullable=False)
    metric_type = Column(String(50))  # gauge, counter, string
    labels = Column(JSONB)  # Additional metadata as JSONB for better performance
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)

class AggregatedMetric(Base):
    __tablename__ = "aggregated_metrics"
    
    id = Column(BigInteger, primary_key=True, index=True)
    device_id = Column(Integer, nullable=False, index=True)
    metric_name = Column(String(100), nullable=False, index=True)
    avg_value = Column(Float)
    min_value = Column(Float)
    max_value = Column(Float)
    count = Column(Integer)
    time_bucket = Column(DateTime(timezone=True), index=True)
    aggregation_interval = Column(String(20))  # 1h, 1d, etc.

class DeviceStatus(Base):
    __tablename__ = "device_status"
    
    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(Integer, nullable=False, index=True)
    status = Column(String(20), nullable=False)  # online, offline, warning
    response_time = Column(Float)  # in milliseconds
    error_message = Column(Text)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)

class AlertHistory(Base):
    __tablename__ = "alert_history"
    
    id = Column(BigInteger, primary_key=True, index=True)
    device_id = Column(Integer, nullable=False, index=True)
    alert_type = Column(String(50), nullable=False)
    severity = Column(String(20), nullable=False)  # critical, warning, info
    message = Column(Text, nullable=False)
    metric_value = Column(Float)
    threshold = Column(Float)
    is_acknowledged = Column(Boolean, default=False)
    acknowledged_by = Column(String(100))
    acknowledged_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)