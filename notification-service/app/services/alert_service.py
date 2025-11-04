from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from app.models import Alert, AlertRule
from app.schemas import AlertCreate, Severity
import logging

logger = logging.getLogger(__name__)

class AlertService:
    """Service for alert management operations"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create_alert(self, alert_data: Dict[str, Any]) -> Alert:
        """Create a new alert"""
        from app.crud import create_alert
        
        # Check if similar alert was recently created (cooldown)
        if self._should_suppress_alert(alert_data):
            logger.info(f"Alert suppressed due to cooldown: {alert_data}")
            return None
        
        alert = create_alert(self.db, alert_data)
        logger.info(f"Created alert: {alert.id} for device {alert.device_id}")
        
        return alert
    
    def acknowledge_alert(self, alert_id: int, acknowledged_by: str) -> Optional[Alert]:
        """Acknowledge an alert"""
        from app.crud import update_alert
        
        alert = update_alert(self.db, alert_id, {
            "is_acknowledged": True,
            "acknowledged_by": acknowledged_by,
            "acknowledged_at": datetime.utcnow()
        })
        
        if alert:
            logger.info(f"Alert {alert_id} acknowledged by {acknowledged_by}")
        
        return alert
    
    def resolve_alert(self, alert_id: int) -> Optional[Alert]:
        """Resolve an alert"""
        from app.crud import update_alert
        
        alert = update_alert(self.db, alert_id, {
            "resolved_at": datetime.utcnow()
        })
        
        if alert:
            logger.info(f"Alert {alert_id} resolved")
        
        return alert
    
    def get_active_alerts(self, device_id: Optional[int] = None) -> List[Alert]:
        """Get active (unresolved) alerts"""
        from app.crud import get_active_alerts
        return get_active_alerts(self.db, device_id)
    
    def get_alerts_by_severity(self, severity: Severity, hours: int = 24) -> List[Alert]:
        """Get alerts by severity from last N hours"""
        from app.crud import get_alerts_by_severity
        return get_alerts_by_severity(self.db, severity, hours)
    
    def _should_suppress_alert(self, alert_data: Dict[str, Any]) -> bool:
        """Check if alert should be suppressed due to cooldown"""
        rule_id = alert_data.get("rule_id")
        device_id = alert_data.get("device_id")
        metric_name = alert_data.get("metric_name")
        
        if not rule_id:
            return False
        
        # Get rule cooldown period
        rule = self.db.query(AlertRule).filter(AlertRule.id == rule_id).first()
        if not rule or rule.cooldown_minutes == 0:
            return False
        
        cooldown_period = timedelta(minutes=rule.cooldown_minutes)
        cutoff_time = datetime.utcnow() - cooldown_period
        
        # Check for recent similar alerts
        recent_alert = self.db.query(Alert).filter(
            Alert.rule_id == rule_id,
            Alert.device_id == device_id,
            Alert.metric_name == metric_name,
            Alert.created_at >= cutoff_time
        ).first()
        
        return recent_alert is not None
    
    def get_alert_stats(self, hours: int = 24) -> Dict[str, Any]:
        """Get alert statistics"""
        from app.crud import get_alerts_count, get_active_alerts_count
        
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        
        # Total alerts in period
        total_alerts = get_alerts_count(self.db, since=cutoff_time)
        
        # Alerts by severity
        critical_alerts = self.db.query(Alert).filter(
            Alert.severity == Severity.CRITICAL,
            Alert.created_at >= cutoff_time
        ).count()
        
        warning_alerts = self.db.query(Alert).filter(
            Alert.severity == Severity.WARNING,
            Alert.created_at >= cutoff_time
        ).count()
        
        info_alerts = self.db.query(Alert).filter(
            Alert.severity == Severity.INFO,
            Alert.created_at >= cutoff_time
        ).count()
        
        # Active alerts
        active_alerts = get_active_alerts_count(self.db)
        
        return {
            "period_hours": hours,
            "total_alerts": total_alerts,
            "active_alerts": active_alerts,
            "by_severity": {
                "critical": critical_alerts,
                "warning": warning_alerts,
                "info": info_alerts
            },
            "acknowledgement_rate": round(
                (total_alerts - active_alerts) / total_alerts * 100, 2
            ) if total_alerts > 0 else 0
        }