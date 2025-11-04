from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, JSON, Float
from sqlalchemy.sql import func
from app.database import Base
import datetime

class Device(Base):
    __tablename__ = "devices"
    
    id = Column(Integer, primary_key=True, index=True)
    ip_address = Column(String(45), unique=True, index=True, nullable=False)  # IPv6 compatible
    hostname = Column(String(255))
    device_type = Column(String(50))  # switch, router, server, firewall
    vendor = Column(String(50))  # cisco, juniper, hpe, etc.
    model = Column(String(100))
    snmp_community = Column(String(100), default="public")
    snmp_version = Column(String(10), default="2c")  # 1, 2c, 3
    is_active = Column(Boolean, default=True)
    polling_interval = Column(Integer, default=60)  # seconds
    last_polled = Column(DateTime(timezone=True))
    last_seen = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

class DeviceMetric(Base):
    __tablename__ = "device_metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(Integer, nullable=False)
    metric_name = Column(String(100), nullable=False)
    metric_value = Column(Float, nullable=False)
    metric_type = Column(String(50))  # gauge, counter, string
    labels = Column(JSON)  # Additional metadata as JSON
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)

class DeviceInterface(Base):
    __tablename__ = "device_interfaces"
    
    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(Integer, nullable=False)
    interface_index = Column(Integer, nullable=False)
    interface_name = Column(String(100))
    description = Column(Text)
    admin_status = Column(String(20))  # up, down, testing
    oper_status = Column(String(20))   # up, down, testing
    speed = Column(Integer)  # in Mbps
    mtu = Column(Integer)
    mac_address = Column(String(17))
    last_updated = Column(DateTime(timezone=True), server_default=func.now())

class PollingJob(Base):
    __tablename__ = "polling_jobs"
    
    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(Integer, nullable=False)
    job_type = Column(String(50), nullable=False)  # discovery, metrics, interface
    status = Column(String(20), default="pending")  # pending, running, completed, failed
    started_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))
    error_message = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())