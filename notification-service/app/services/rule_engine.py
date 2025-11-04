import asyncio
import logging
from typing import Dict, List, Any, Optional
from sqlalchemy.orm import Session
from datetime import datetime
from app.database import get_db
from app.models import AlertRule
from app.schemas import RuleEvaluationRequest, Severity
from app.services.alert_service import AlertService
from app.services.notification_service import NotificationService

logger = logging.getLogger(__name__)

class RuleEngine:
    """Rule engine for evaluating alert conditions"""
    
    def __init__(self):
        self.is_running = False
        self.active_rules: Dict[int, AlertRule] = {}
        self.metrics_processed = 0
        self.alerts_triggered = 0
        self.db_session = None
        self.alert_service = None
        self.notification_service = None
    
    async def start(self):
        """Start the rule engine"""
        if self.is_running:
            return
        
        self.is_running = True
        self.db_session = next(get_db())
        self.alert_service = AlertService(self.db_session)
        self.notification_service = NotificationService(self.db_session)
        
        # Load active rules
        await self._load_active_rules()
        
        logger.info("Rule engine started")
    
    async def stop(self):
        """Stop the rule engine"""
        self.is_running = False
        if self.db_session:
            self.db_session.close()
        logger.info("Rule engine stopped")
    
    async def _load_active_rules(self):
        """Load all active alert rules from database"""
        try:
            rules = self.db_session.query(AlertRule).filter(AlertRule.is_active == True).all()
            self.active_rules = {rule.id: rule for rule in rules}
            logger.info(f"Loaded {len(self.active_rules)} active rules")
        except Exception as e:
            logger.error(f"Error loading active rules: {str(e)}")
    
    async def evaluate_metric(self, evaluation_request: RuleEvaluationRequest) -> List[Dict[str, Any]]:
        """Evaluate a metric against all active rules"""
        triggered_rules = []
        alerts_created = []
        
        for rule_id, rule in self.active_rules.items():
            try:
                # Check if rule applies to this metric
                if rule.metric_name != evaluation_request.metric_name:
                    continue
                
                # Evaluate rule condition
                is_triggered = self._evaluate_condition(
                    rule.condition_type,
                    rule.condition,
                    evaluation_request.metric_value
                )
                
                if is_triggered:
                    triggered_rules.append({
                        "rule_id": rule_id,
                        "rule_name": rule.name,
                        "severity": rule.severity,
                        "metric_value": evaluation_request.metric_value,
                        "condition": rule.condition
                    })
                    
                    # Create alert
                    alert_data = {
                        "rule_id": rule_id,
                        "device_id": evaluation_request.device_id,
                        "device_ip": "unknown",  # Would need device service to get IP
                        "metric_name": evaluation_request.metric_name,
                        "metric_value": evaluation_request.metric_value,
                        "threshold_value": rule.condition.get("threshold"),
                        "severity": rule.severity,
                        "message": self._generate_alert_message(rule, evaluation_request)
                    }
                    
                    alert = self.alert_service.create_alert(alert_data)
                    if alert:
                        alerts_created.append(alert.id)
                        
                        # Send notifications
                        await self.notification_service.send_alert_notifications(alert)
                        
                        self.alerts_triggered += 1
            
            except Exception as e:
                logger.error(f"Error evaluating rule {rule_id}: {str(e)}")
        
        self.metrics_processed += 1
        
        return {
            "triggered_rules": triggered_rules,
            "alerts_created": alerts_created
        }
    
    def _evaluate_condition(self, condition_type: str, condition: Dict[str, Any], metric_value: float) -> bool:
        """Evaluate a specific condition"""
        try:
            if condition_type == "threshold":
                return self._evaluate_threshold_condition(condition, metric_value)
            elif condition_type == "anomaly":
                return self._evaluate_anomaly_condition(condition, metric_value)
            elif condition_type == "pattern":
                return self._evaluate_pattern_condition(condition, metric_value)
            else:
                logger.warning(f"Unknown condition type: {condition_type}")
                return False
        except Exception as e:
            logger.error(f"Error evaluating condition: {str(e)}")
            return False
    
    def _evaluate_threshold_condition(self, condition: Dict[str, Any], metric_value: float) -> bool:
        """Evaluate threshold condition"""
        operator = condition.get("operator")
        threshold = condition.get("threshold")
        
        if operator == "gt":
            return metric_value > threshold
        elif operator == "gte":
            return metric_value >= threshold
        elif operator == "lt":
            return metric_value < threshold
        elif operator == "lte":
            return metric_value <= threshold
        elif operator == "eq":
            return metric_value == threshold
        elif operator == "neq":
            return metric_value != threshold
        else:
            logger.warning(f"Unknown threshold operator: {operator}")
            return False
    
    def _evaluate_anomaly_condition(self, condition: Dict[str, Any], metric_value: float) -> bool:
        """Evaluate anomaly detection condition"""
        # Simple standard deviation based anomaly detection
        mean = condition.get("mean", 0)
        std_dev = condition.get("std_dev", 1)
        sensitivity = condition.get("sensitivity", 3)  # Number of standard deviations
        
        deviation = abs(metric_value - mean)
        return deviation > (sensitivity * std_dev)
    
    def _evaluate_pattern_condition(self, condition: Dict[str, Any], metric_value: float) -> bool:
        """Evaluate pattern matching condition"""
        # This would be more complex in a real implementation
        pattern_type = condition.get("pattern_type")
        
        if pattern_type == "spike":
            # Detect sudden spikes (simplified)
            recent_avg = condition.get("recent_average", 0)
            spike_threshold = condition.get("spike_threshold", 2.0)  # 200% increase
            return metric_value > (recent_avg * spike_threshold)
        
        elif pattern_type == "drop":
            # Detect sudden drops (simplified)
            recent_avg = condition.get("recent_average", 0)
            drop_threshold = condition.get("drop_threshold", 0.5)  # 50% decrease
            return metric_value < (recent_avg * drop_threshold)
        
        return False
    
    def _generate_alert_message(self, rule: AlertRule, evaluation_request: RuleEvaluationRequest) -> str:
        """Generate alert message based on rule and metric data"""
        if rule.condition_type == "threshold":
            operator = rule.condition.get("operator", "")
            threshold = rule.condition.get("threshold", 0)
            
            operator_map = {
                "gt": "exceeded",
                "gte": "reached or exceeded", 
                "lt": "dropped below",
                "lte": "reached or dropped below",
                "eq": "equals",
                "neq": "does not equal"
            }
            
            return (f"Metric {evaluation_request.metric_name} {operator_map.get(operator, 'violated')} "
                   f"threshold {threshold}. Current value: {evaluation_request.metric_value}")
        
        elif rule.condition_type == "anomaly":
            return (f"Anomaly detected in metric {evaluation_request.metric_name}. "
                   f"Current value: {evaluation_request.metric_value}")
        
        elif rule.condition_type == "pattern":
            return (f"Pattern detected in metric {evaluation_request.metric_name}. "
                   f"Current value: {evaluation_request.metric_value}")
        
        return f"Alert triggered for metric {evaluation_request.metric_name}"
    
    async def add_rule(self, rule: AlertRule):
        """Add a new rule to the active rules"""
        self.active_rules[rule.id] = rule
        logger.info(f"Added rule to engine: {rule.name}")
    
    async def remove_rule(self, rule_id: int):
        """Remove a rule from active rules"""
        if rule_id in self.active_rules:
            del self.active_rules[rule_id]
            logger.info(f"Removed rule from engine: {rule_id}")
    
    async def reload_rules(self):
        """Reload all rules from database"""
        await self._load_active_rules()
        logger.info("Rules reloaded")
    
    def get_engine_stats(self) -> Dict[str, Any]:
        """Get rule engine statistics"""
        return {
            "is_running": self.is_running,
            "active_rules": len(self.active_rules),
            "metrics_processed": self.metrics_processed,
            "alerts_triggered": self.alerts_triggered,
            "rules": list(self.active_rules.keys())
        }