from pydantic import BaseModel, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

class Severity(str, Enum):
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"

class ChannelType(str, Enum):
    EMAIL = "email"
    SLACK = "slack"
    WEBHOOK = "webhook"

class ConditionType(str, Enum):
    THRESHOLD = "threshold"
    ANOMALY = "anomaly"
    PATTERN = "pattern"

# Alert Rule schemas
class AlertRuleBase(BaseModel):
    name: str
    description: Optional[str] = None
    condition_type: ConditionType
    metric_name: str
    condition: Dict[str, Any]
    severity: Severity
    is_active: bool = True
    enabled_channels: List[str] = ["email"]
    cooldown_minutes: int = 5

class AlertRuleCreate(AlertRuleBase):
    pass

class AlertRuleUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    condition_type: Optional[ConditionType] = None
    metric_name: Optional[str] = None
    condition: Optional[Dict[str, Any]] = None
    severity: Optional[Severity] = None
    is_active: Optional[bool] = None
    enabled_channels: Optional[List[str]] = None
    cooldown_minutes: Optional[int] = None

class AlertRuleResponse(AlertRuleBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True

# Alert schemas
class AlertBase(BaseModel):
    rule_id: int
    device_id: int
    device_ip: str
    metric_name: str
    metric_value: Optional[float] = None
    threshold_value: Optional[float] = None
    severity: Severity
    message: str

class AlertCreate(AlertBase):
    pass

class AlertResponse(AlertBase):
    id: int
    is_acknowledged: bool
    acknowledged_by: Optional[str]
    acknowledged_at: Optional[datetime]
    resolved_at: Optional[datetime]
    created_at: datetime
    
    class Config:
        from_attributes = True

class AlertUpdate(BaseModel):
    is_acknowledged: Optional[bool] = None
    acknowledged_by: Optional[str] = None

# Notification schemas
class NotificationBase(BaseModel):
    alert_id: int
    channel: str
    recipient: str
    subject: str
    message: str

class NotificationCreate(NotificationBase):
    pass

class NotificationResponse(NotificationBase):
    id: int
    status: str
    sent_at: Optional[datetime]
    error_message: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True

# Notification Channel schemas
class NotificationChannelBase(BaseModel):
    name: str
    channel_type: ChannelType
    config: Dict[str, Any]
    is_active: bool = True

class NotificationChannelCreate(NotificationChannelBase):
    pass

class NotificationChannelResponse(NotificationChannelBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True

# Template schemas
class NotificationTemplateBase(BaseModel):
    name: str
    channel: str
    subject_template: str
    message_template: str
    is_default: bool = False

class NotificationTemplateCreate(NotificationTemplateBase):
    pass

class NotificationTemplateResponse(NotificationTemplateBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True

# Rule Evaluation schemas
class RuleEvaluationRequest(BaseModel):
    device_id: int
    metric_name: str
    metric_value: float
    timestamp: datetime

class RuleEvaluationResponse(BaseModel):
    triggered_rules: List[Dict[str, Any]]
    alerts_created: List[int]