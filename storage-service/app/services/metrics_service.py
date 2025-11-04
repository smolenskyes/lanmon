from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func, text
from datetime import datetime, timedelta
from app.models import DeviceMetric, AggregatedMetric, Device

class MetricsService:
    """Service for metrics data operations and analytics"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def store_metric(self, metric_data: Dict[str, Any]) -> DeviceMetric:
        """Store a single metric"""
        from app.crud import create_device_metric
        return create_device_metric(self.db, metric_data)
    
    def store_metrics_batch(self, metrics_data: List[Dict[str, Any]]) -> List[DeviceMetric]:
        """Store multiple metrics in batch"""
        metrics = []
        for metric_data in metrics_data:
            metric = self.store_metric(metric_data)
            metrics.append(metric)
        return metrics
    
    def get_metrics(self, query: Dict[str, Any]) -> List[DeviceMetric]:
        """Get metrics based on query parameters"""
        from app.crud import get_metrics_query
        
        return get_metrics_query(self.db, **query)
    
    def get_aggregated_metrics(self, device_id: int, metric_name: str, 
                             start_time: datetime, end_time: datetime,
                             aggregation_interval: str = "1 hour") -> List[AggregatedMetric]:
        """Get aggregated metrics for a device"""
        # This would use TimescaleDB continuous aggregates
        query = self.db.query(AggregatedMetric).filter(
            AggregatedMetric.device_id == device_id,
            AggregatedMetric.metric_name == metric_name,
            AggregatedMetric.time_bucket >= start_time,
            AggregatedMetric.time_bucket <= end_time,
            AggregatedMetric.aggregation_interval == aggregation_interval
        ).order_by(AggregatedMetric.time_bucket).all()
        
        return query
    
    def get_metrics_summary(self, device_id: int, metric_name: str, 
                           hours: int = 24) -> Dict[str, Any]:
        """Get comprehensive metrics summary"""
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=hours)
        
        # Get basic statistics
        stats = self.db.query(
            func.count(DeviceMetric.id).label('count'),
            func.avg(DeviceMetric.metric_value).label('avg'),
            func.min(DeviceMetric.metric_value).label('min'),
            func.max(DeviceMetric.metric_value).label('max'),
            func.stddev(DeviceMetric.metric_value).label('stddev')
        ).filter(
            DeviceMetric.device_id == device_id,
            DeviceMetric.metric_name == metric_name,
            DeviceMetric.timestamp >= start_time,
            DeviceMetric.timestamp <= end_time
        ).first()
        
        # Get latest value
        latest = self.db.query(DeviceMetric).filter(
            DeviceMetric.device_id == device_id,
            DeviceMetric.metric_name == metric_name
        ).order_by(DeviceMetric.timestamp.desc()).first()
        
        return {
            "device_id": device_id,
            "metric_name": metric_name,
            "period_hours": hours,
            "count": stats.count or 0,
            "average": float(stats.avg) if stats.avg else 0,
            "minimum": float(stats.min) if stats.min else 0,
            "maximum": float(stats.max) if stats.max else 0,
            "stddev": float(stats.stddev) if stats.stddev else 0,
            "latest_value": latest.metric_value if latest else None,
            "latest_timestamp": latest.timestamp if latest else None
        }
    
    def get_trend_analysis(self, device_id: int, metric_name: str, 
                          period_hours: int = 24) -> Dict[str, Any]:
        """Analyze trend for a metric"""
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=period_hours)
        half_time = start_time + (end_time - start_time) / 2
        
        # First half average
        first_half_avg = self.db.query(
            func.avg(DeviceMetric.metric_value)
        ).filter(
            DeviceMetric.device_id == device_id,
            DeviceMetric.metric_name == metric_name,
            DeviceMetric.timestamp >= start_time,
            DeviceMetric.timestamp < half_time
        ).scalar()
        
        # Second half average
        second_half_avg = self.db.query(
            func.avg(DeviceMetric.metric_value)
        ).filter(
            DeviceMetric.device_id == device_id,
            DeviceMetric.metric_name == metric_name,
            DeviceMetric.timestamp >= half_time,
            DeviceMetric.timestamp <= end_time
        ).scalar()
        
        if not first_half_avg or not second_half_avg:
            return {
                "trend": "unknown",
                "change_percentage": 0,
                "confidence": 0
            }
        
        change_percentage = ((second_half_avg - first_half_avg) / first_half_avg) * 100
        
        if abs(change_percentage) < 5:
            trend = "stable"
            confidence = 0.8
        elif change_percentage > 0:
            trend = "increasing"
            confidence = min(0.95, abs(change_percentage) / 100)
        else:
            trend = "decreasing"
            confidence = min(0.95, abs(change_percentage) / 100)
        
        return {
            "device_id": device_id,
            "metric_name": metric_name,
            "trend": trend,
            "change_percentage": round(change_percentage, 2),
            "first_half_avg": float(first_half_avg),
            "second_half_avg": float(second_half_avg),
            "confidence": round(confidence, 2)
        }
    
    def get_metrics_count_since(self, hours: int = 24) -> int:
        """Get count of metrics stored since specified hours"""
        start_time = datetime.utcnow() - timedelta(hours=hours)
        
        count = self.db.query(func.count(DeviceMetric.id)).filter(
            DeviceMetric.timestamp >= start_time
        ).scalar()
        
        return count or 0
    
    def create_continuous_aggregates(self):
        """Create TimescaleDB continuous aggregates for better performance"""
        # This would be called during database initialization
        queries = [
            """
            CREATE MATERIALIZED VIEW IF NOT EXISTS metrics_1h
            WITH (timescaledb.continuous) AS
            SELECT
                device_id,
                metric_name,
                time_bucket('1 hour', timestamp) AS bucket,
                avg(metric_value) as avg_value,
                min(metric_value) as min_value,
                max(metric_value) as max_value,
                count(*) as count
            FROM device_metrics
            GROUP BY device_id, metric_name, bucket
            """,
            """
            CREATE MATERIALIZED VIEW IF NOT EXISTS metrics_1d
            WITH (timescaledb.continuous) AS
            SELECT
                device_id,
                metric_name,
                time_bucket('1 day', timestamp) AS bucket,
                avg(metric_value) as avg_value,
                min(metric_value) as min_value,
                max(metric_value) as max_value,
                count(*) as count
            FROM device_metrics
            GROUP BY device_id, metric_name, bucket
            """
        ]
        
        for query in queries:
            try:
                self.db.execute(text(query))
                self.db.commit()
            except Exception as e:
                self.db.rollback()
                print(f"Error creating continuous aggregate: {e}")