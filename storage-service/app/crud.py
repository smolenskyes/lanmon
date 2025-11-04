from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from datetime import datetime
from typing import List, Optional
from app.models import Device, DeviceMetric, DeviceStatus, AggregatedMetric

# Device CRUD operations
def get_device(db: Session, device_id: int) -> Device:
    """Get device by ID"""
    return db.query(Device).filter(Device.id == device_id).first()

def get_device_by_ip(db: Session, ip_address: str) -> Device:
    """Get device by IP address"""
    return db.query(Device).filter(Device.ip_address == ip_address).first()

def get_devices(db: Session, skip: int = 0, limit: int = 100) -> List[Device]:
    """Get multiple devices"""
    return db.query(Device).offset(skip).limit(limit).all()

def get_devices_count(db: Session) -> int:
    """Get total number of devices"""
    return db.query(Device).count()

# Metric CRUD operations
def create_device_metric(db: Session, metric_data: dict) -> DeviceMetric:
    """Create device metric"""
    db_metric = DeviceMetric(**metric_data)
    db.add(db_metric)
    db.commit()
    db.refresh(db_metric)
    return db_metric

def get_metrics_count(db: Session) -> int:
    """Get total number of metrics"""
    return db.query(DeviceMetric).count()

def get_metrics_query(db: Session, **filters) -> List[DeviceMetric]:
    """Get metrics with flexible filtering"""
    query = db.query(DeviceMetric)
    
    if 'device_ids' in filters and filters['device_ids']:
        query = query.filter(DeviceMetric.device_id.in_(filters['device_ids']))
    
    if 'metric_names' in filters and filters['metric_names']:
        query = query.filter(DeviceMetric.metric_name.in_(filters['metric_names']))
    
    if 'start_time' in filters and filters['start_time']:
        query = query.filter(DeviceMetric.timestamp >= filters['start_time'])
    
    if 'end_time' in filters and filters['end_time']:
        query = query.filter(DeviceMetric.timestamp <= filters['end_time'])
    
    if 'limit' in filters:
        query = query.limit(filters['limit'])
    
    return query.order_by(desc(DeviceMetric.timestamp)).all()

def get_latest_metrics(db: Session, device_id: int) -> dict:
    """Get latest metrics for a device"""
    # Get the latest timestamp for the device
    latest_timestamp = db.query(
        func.max(DeviceMetric.timestamp)
    ).filter(
        DeviceMetric.device_id == device_id
    ).scalar()
    
    if not latest_timestamp:
        return {}
    
    # Get all metrics at that timestamp
    latest_metrics = db.query(DeviceMetric).filter(
        DeviceMetric.device_id == device_id,
        DeviceMetric.timestamp == latest_timestamp
    ).all()
    
    return {metric.metric_name: metric.metric_value for metric in latest_metrics}

# Device Status CRUD operations
def create_device_status(db: Session, status_data: dict) -> DeviceStatus:
    """Create device status record"""
    db_status = DeviceStatus(**status_data)
    db.add(db_status)
    db.commit()
    db.refresh(db_status)
    return db_status

def get_current_device_status(db: Session, device_id: int) -> Optional[DeviceStatus]:
    """Get current device status"""
    return db.query(DeviceStatus).filter(
        DeviceStatus.device_id == device_id
    ).order_by(desc(DeviceStatus.timestamp)).first()

def get_device_status_history(db: Session, device_id: int, 
                            start_time: datetime, end_time: datetime) -> List[DeviceStatus]:
    """Get device status history"""
    return db.query(DeviceStatus).filter(
        DeviceStatus.device_id == device_id,
        DeviceStatus.timestamp >= start_time,
        DeviceStatus.timestamp <= end_time
    ).order_by(DeviceStatus.timestamp).all()