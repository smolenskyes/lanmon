from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta
from app.database import get_db
from app.schemas import MetricResponse, MetricsQuery, AnalyticsQuery, AnalyticsResponse
from app.services.metrics_service import MetricsService
from app.crud import get_device
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

@router.post("/query", response_model=List[MetricResponse])
async def query_metrics(
    query: MetricsQuery,
    db: Session = Depends(get_db)
):
    """Query metrics with flexible filters"""
    try:
        metrics_service = MetricsService(db)
        
        # Build query parameters
        query_params = {
            "device_ids": query.device_ids,
            "metric_names": query.metric_names,
            "start_time": query.start_time,
            "end_time": query.end_time,
            "limit": query.limit
        }
        
        # Remove None values
        query_params = {k: v for k, v in query_params.items() if v is not None}
        
        metrics = metrics_service.get_metrics(query_params)
        
        return metrics
        
    except Exception as e:
        logger.error(f"Metrics query failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Query failed: {str(e)}"
        )

@router.get("/device/{device_id}", response_model=List[MetricResponse])
async def get_device_metrics(
    device_id: int,
    metric_name: Optional[str] = None,
    hours: Optional[int] = 24,
    limit: int = 1000,
    db: Session = Depends(get_db)
):
    """Get metrics for a specific device"""
    # Verify device exists
    device = get_device(db, device_id)
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found"
        )
    
    try:
        metrics_service = MetricsService(db)
        
        # Calculate time range
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=hours)
        
        metric_names = [metric_name] if metric_name else None
        
        metrics = metrics_service.get_metrics({
            "device_ids": [device_id],
            "metric_names": metric_names,
            "start_time": start_time,
            "end_time": end_time,
            "limit": limit
        })
        
        return metrics
        
    except Exception as e:
        logger.error(f"Error getting device metrics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get device metrics"
        )

@router.get("/device/{device_id}/summary")
async def get_device_metrics_summary(
    device_id: int,
    metric_name: str,
    hours: int = 24,
    db: Session = Depends(get_db)
):
    """Get metrics summary for a device"""
    # Verify device exists
    device = get_device(db, device_id)
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found"
        )
    
    try:
        metrics_service = MetricsService(db)
        summary = metrics_service.get_metrics_summary(device_id, metric_name, hours)
        
        return summary
        
    except Exception as e:
        logger.error(f"Error getting metrics summary: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get metrics summary"
        )

@router.get("/device/{device_id}/latest")
async def get_latest_device_metrics(
    device_id: int,
    db: Session = Depends(get_db)
):
    """Get latest metrics for a device"""
    # Verify device exists
    device = get_device(db, device_id)
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found"
        )
    
    try:
        from app.crud import get_latest_metrics
        
        latest_metrics = get_latest_metrics(db, device_id)
        
        return {
            "device_id": device_id,
            "timestamp": datetime.utcnow(),
            "metrics": latest_metrics
        }
        
    except Exception as e:
        logger.error(f"Error getting latest metrics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get latest metrics"
        )