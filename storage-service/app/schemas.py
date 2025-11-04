from pydantic import BaseModel, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

class TimeRange(str, Enum):
    HOUR = "1h"
    DAY = "24h"
    WEEK = "7d"
    MONTH = "30d"
    YEAR = "1y"

class AggregationInterval(str, Enum):
    MINUTE = "1m"
    HOUR = "1h"
    DAY = "1d"
    WEEK = "1w"

# Device schemas
class DeviceBase(BaseModel):
    ip_address: str
    hostname: Optional[str] = None
    device_type: Optional[str] = None
    vendor: Optional[str] = None
    model: Optional[str] = None
    snmp_community: str = "public"
    snmp_version: str = "2c"
    polling_interval: int = 60

class DeviceResponse(DeviceBase):
    id: int
    is_active: bool
    last_polled: Optional[datetime]
    last_seen: Optional[datetime]
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True

# Device Status schemas
class DeviceStatusBase(BaseModel):
    device_id: int
    status: str
    response_time: Optional[float] = None
    error_message: Optional[str] = None

class DeviceStatusResponse(DeviceStatusBase):
    id: int
    timestamp: datetime
    
    class Config:
        from_attributes = True

# Metric schemas
class MetricBase(BaseModel):
    device_id: int
    metric_name: str
    metric_value: float
    metric_type: str = "gauge"
    labels: Optional[Dict[str, Any]] = None

class MetricResponse(MetricBase):
    id: int
    timestamp: datetime
    
    class Config:
        from_attributes = True

class AggregatedMetricResponse(BaseModel):
    device_id: int
    metric_name: str
    avg_value: float
    min_value: float
    max_value: float
    count: int
    time_bucket: datetime
    aggregation_interval: str
    
    class Config:
        from_attributes = True

# Query schemas
class MetricsQuery(BaseModel):
    device_ids: Optional[List[int]] = None
    metric_names: Optional[List[str]] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    limit: int = 1000
    aggregation: Optional[AggregationInterval] = None

class AnalyticsQuery(BaseModel):
    device_id: int
    metric_name: str
    time_range: TimeRange = TimeRange.DAY
    aggregation: AggregationInterval = AggregationInterval.HOUR

# Analytics schemas
class AnalyticsResponse(BaseModel):
    device_id: int
    metric_name: str
    time_range: str
    data: List[Dict[str, Any]]
    summary: Dict[str, Any]

class TrendAnalysis(BaseModel):
    device_id: int
    metric_name: str
    trend: str  # increasing, decreasing, stable
    change_percentage: float
    current_value: float
    previous_value: float
    confidence: float

# Storage stats schemas
class StorageStats(BaseModel):
    total_devices: int
    total_metrics: int
    metrics_last_24h: int
    database_size: str
    retention_policies: Dict[str, Any]