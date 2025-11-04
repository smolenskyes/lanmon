from typing import List, Dict, Any
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from app.models import DeviceMetric, Device

class MetricsService:
    """Service for metrics data operations"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_device_metrics(self, device_id: int, metric_names: List[str] = None, 
                          start_time: datetime = None, end_time: datetime = None,
                          limit: int = 1000) -> List[DeviceMetric]:
        """Get metrics for a specific device"""
        query = self.db.query(DeviceMetric).filter(DeviceMetric.device_id == device_id)
        
        if metric_names:
            query = query.filter(DeviceMetric.metric_name.in_(metric_names))
        
        if start_time:
            query = query.filter(DeviceMetric.timestamp >= start_time)
        
        if end_time:
            query = query.filter(DeviceMetric.timestamp <= end_time)
        
        return query.order_by(DeviceMetric.timestamp.desc()).limit(limit).all()
    
    def get_latest_metrics(self, device_id: int, metric_names: List[str] = None) -> Dict[str, Any]:
        """Get latest metrics for a device"""
        query = self.db.query(DeviceMetric).filter(DeviceMetric.device_id == device_id)
        
        if metric_names:
            query = query.filter(DeviceMetric.metric_name.in_(metric_names))
        
        # Get the latest timestamp
        latest_timestamp = query.order_by(DeviceMetric.timestamp.desc()).first()
        
        if not latest_timestamp:
            return {}
        
        # Get all metrics at that timestamp
        latest_metrics = query.filter(
            DeviceMetric.timestamp == latest_timestamp.timestamp
        ).all()
        
        return {metric.metric_name: metric.metric_value for metric in latest_metrics}
    
    def get_metrics_summary(self, device_id: int, hours: int = 24) -> Dict[str, Any]:
        """Get metrics summary for a device over time period"""
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=hours)
        
        metrics = self.get_device_metrics(device_id, start_time=start_time, end_time=end_time)
        
        summary = {}
        for metric in metrics:
            if metric.metric_name not in summary:
                summary[metric.metric_name] = {
                    "values": [],
                    "timestamps": []
                }
            
            summary[metric.metric_name]["values"].append(metric.metric_value)
            summary[metric.metric_name]["timestamps"].append(metric.timestamp)
        
        # Calculate basic statistics
        for metric_name, data in summary.items():
            values = data["values"]
            if values:
                data["min"] = min(values)
                data["max"] = max(values)
                data["avg"] = sum(values) / len(values)
                data["latest"] = values[-1]
        
        return summary