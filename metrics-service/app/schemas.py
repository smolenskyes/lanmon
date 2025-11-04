from pydantic import BaseModel, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from ipaddress import IPv4Address, IPv6Address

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

    @validator('ip_address')
    def validate_ip_address(cls, v):
        try:
            # Try IPv4
            IPv4Address(v)
        except ValueError:
            try:
                # Try IPv6
                IPv6Address(v)
            except ValueError:
                raise ValueError('Invalid IP address format')
        return v

class DeviceCreate(DeviceBase):
    pass

class DeviceUpdate(BaseModel):
    hostname: Optional[str] = None
    device_type: Optional[str] = None
    vendor: Optional[str] = None
    model: Optional[str] = None
    snmp_community: Optional[str] = None
    polling_interval: Optional[int] = None
    is_active: Optional[bool] = None

class DeviceResponse(DeviceBase):
    id: int
    is_active: bool
    last_polled: Optional[datetime]
    last_seen: Optional[datetime]
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True

# Metric schemas
class MetricBase(BaseModel):
    device_id: int
    metric_name: str
    metric_value: float
    metric_type: str = "gauge"
    labels: Optional[Dict[str, Any]] = None

class MetricCreate(MetricBase):
    pass

class MetricResponse(MetricBase):
    id: int
    timestamp: datetime
    
    class Config:
        from_attributes = True

# Interface schemas
class InterfaceBase(BaseModel):
    device_id: int
    interface_index: int
    interface_name: str
    description: Optional[str] = None
    admin_status: str
    oper_status: str
    speed: Optional[int] = None
    mtu: Optional[int] = None
    mac_address: Optional[str] = None

class InterfaceCreate(InterfaceBase):
    pass

class InterfaceResponse(InterfaceBase):
    id: int
    last_updated: datetime
    
    class Config:
        from_attributes = True

# Polling schemas
class PollingJobBase(BaseModel):
    device_id: int
    job_type: str

class PollingJobResponse(PollingJobBase):
    id: int
    status: str
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    error_message: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True

# Discovery schemas
class DiscoveryRequest(BaseModel):
    network_range: str  # CIDR notation, e.g., "192.168.1.0/24"
    snmp_community: str = "public"

class DiscoveryResponse(BaseModel):
    discovered_devices: List[Dict[str, Any]]
    total_found: int

# SNMP schemas
class SNMPWalkRequest(BaseModel):
    device_ip: str
    oid: str
    snmp_community: Optional[str] = None

class SNMPWalkResponse(BaseModel):
    results: Dict[str, str]

class SNMPGetRequest(BaseModel):
    device_ip: str
    oids: List[str]
    snmp_community: Optional[str] = None

class SNMPGetResponse(BaseModel):
    results: Dict[str, Any]