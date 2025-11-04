from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from app.database import get_db
from app.schemas import AnalyticsQuery, AnalyticsResponse, TrendAnalysis
from app.services.metrics_service import MetricsService
from app.crud import get_device
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

@router.post("/trends", response_model=TrendAnalysis)
async def analyze_trends(
    query: AnalyticsQuery,
    db: Session = Depends(get_db)
):
    """Analyze trends for a specific metric"""
    # Verify device exists
    device = get_device(db, query.device_id)
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found"
        )
    
    try:
        metrics_service = MetricsService(db)
        
        # Convert time range to hours
        time_ranges = {
            "1h": 1,
            "24h": 24,
            "7d": 168,
            "30d": 720,
            "1y": 8760
        }
        
        hours = time_ranges.get(query.time_range, 24)
        trend_analysis = metrics_service.get_trend_analysis(
            query.device_id, 
            query.metric_name, 
            hours
        )
        
        return TrendAnalysis(**trend_analysis)
        
    except Exception as e:
        logger.error(f"Trend analysis failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Trend analysis failed: {str(e)}"
        )

@router.post("/metrics", response_model=AnalyticsResponse)
async def get_analytics_metrics(
    query: AnalyticsQuery,
    db: Session = Depends(get_db)
):
    """Get analytics data for metrics with aggregation"""
    # Verify device exists
    device = get_device(db, query.device_id)
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found"
        )
    
    try:
        metrics_service = MetricsService(db)
        
        # Calculate time range
        time_ranges = {
            "1h": timedelta(hours=1),
            "24h": timedelta(hours=24),
            "7d": timedelta(days=7),
            "30d": timedelta(days=30),
            "1y": timedelta(days=365)
        }
        
        end_time = datetime.utcnow()
        start_time = end_time - time_ranges.get(query.time_range, timedelta(hours=24))
        
        # Get aggregated metrics
        aggregation_intervals = {
            "1m": "1 minute",
            "1h": "1 hour",
            "1d": "1 day",
            "1w": "1 week"
        }
        
        aggregation = aggregation_intervals.get(query.aggregation, "1 hour")
        aggregated_metrics = metrics_service.get_aggregated_metrics(
            query.device_id,
            query.metric_name,
            start_time,
            end_time,
            aggregation
        )
        
        # Format response data
        data = []
        for metric in aggregated_metrics:
            data.append({
                "timestamp": metric.time_bucket,
                "avg_value": metric.avg_value,
                "min_value": metric.min_value,
                "max_value": metric.max_value,
                "count": metric.count
            })
        
        # Get summary
        summary = metrics_service.get_metrics_summary(
            query.device_id,
            query.metric_name,
            hours=time_ranges[query.time_range].total_seconds() / 3600
        )
        
        return AnalyticsResponse(
            device_id=query.device_id,
            metric_name=query.metric_name,
            time_range=query.time_range,
            data=data,
            summary=summary
        )
        
    except Exception as e:
        logger.error(f"Analytics query failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Analytics query failed: {str(e)}"
        )

@router.get("/top-metrics")
async def get_top_metrics(
    metric_name: str,
    top_n: int = 10,
    hours: int = 24,
    db: Session = Depends(get_db)
):
    """Get top N devices by metric value"""
    try:
        from sqlalchemy import func, desc
        
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=hours)
        
        # Get latest metric value for each device
        from app.models import DeviceMetric, Device
        from sqlalchemy import distinct
        
        # Subquery to get latest metric for each device
        latest_metrics = db.query(
            DeviceMetric.device_id,
            func.max(DeviceMetric.timestamp).label('latest_timestamp')
        ).filter(
            DeviceMetric.metric_name == metric_name,
            DeviceMetric.timestamp >= start_time
        ).group_by(DeviceMetric.device_id).subquery()
        
        # Main query to get metric values
        top_metrics = db.query(
            Device.id,
            Device.hostname,
            Device.ip_address,
            DeviceMetric.metric_value,
            DeviceMetric.timestamp
        ).join(
            latest_metrics,
            (DeviceMetric.device_id == latest_metrics.c.device_id) &
            (DeviceMetric.timestamp == latest_metrics.c.latest_timestamp)
        ).join(
            Device,
            Device.id == DeviceMetric.device_id
        ).filter(
            DeviceMetric.metric_name == metric_name
        ).order_by(desc(DeviceMetric.metric_value)).limit(top_n).all()
        
        result = []
        for metric in top_metrics:
            result.append({
                "device_id": metric.id,
                "hostname": metric.hostname,
                "ip_address": metric.ip_address,
                "metric_value": metric.metric_value,
                "timestamp": metric.timestamp
            })
        
        return {
            "metric_name": metric_name,
            "top_n": top_n,
            "period_hours": hours,
            "results": result
        }
        
    except Exception as e:
        logger.error(f"Top metrics query failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Top metrics query failed: {str(e)}"
        )