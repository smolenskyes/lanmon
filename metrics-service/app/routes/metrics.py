from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta
from app.database import get_db
from app.schemas import MetricResponse, SNMPWalkRequest, SNMPWalkResponse, SNMPGetRequest, SNMPGetResponse
from app.models import DeviceMetric
from app.services.metrics_service import MetricsService
from app.utils.snmp_utils import SNMPClient
from app.crud import get_device
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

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
    
    metrics_service = MetricsService(db)
    
    # Calculate time range
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(hours=hours)
    
    metric_names = [metric_name] if metric_name else None
    
    metrics = metrics_service.get_device_metrics(
        device_id, 
        metric_names=metric_names,
        start_time=start_time,
        end_time=end_time,
        limit=limit
    )
    
    return metrics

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
    
    metrics_service = MetricsService(db)
    latest_metrics = metrics_service.get_latest_metrics(device_id)
    
    return {
        "device_id": device_id,
        "timestamp": datetime.utcnow(),
        "metrics": latest_metrics
    }

@router.get("/device/{device_id}/summary")
async def get_device_metrics_summary(
    device_id: int,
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
    
    metrics_service = MetricsService(db)
    summary = metrics_service.get_metrics_summary(device_id, hours=hours)
    
    return {
        "device_id": device_id,
        "period_hours": hours,
        "summary": summary
    }

@router.post("/snmp/walk", response_model=SNMPWalkResponse)
async def snmp_walk(snmp_request: SNMPWalkRequest):
    """Perform SNMP walk on a device"""
    try:
        snmp_client = SNMPClient(snmp_request.snmp_community)
        results = await snmp_client.snmp_walk(snmp_request.device_ip, snmp_request.oid)
        
        return SNMPWalkResponse(results=results)
        
    except Exception as e:
        logger.error(f"SNMP walk failed for {snmp_request.device_ip}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"SNMP walk failed: {str(e)}"
        )

@router.post("/snmp/get", response_model=SNMPGetResponse)
async def snmp_get(snmp_request: SNMPGetRequest):
    """Perform SNMP get on a device"""
    try:
        snmp_client = SNMPClient(snmp_request.snmp_community)
        results = await snmp_client.snmp_get(snmp_request.device_ip, snmp_request.oids)
        
        return SNMPGetResponse(results=results)
        
    except Exception as e:
        logger.error(f"SNMP get failed for {snmp_request.device_ip}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"SNMP get failed: {str(e)}"
        )

@router.post("/device/{device_id}/poll-now")
async def poll_device_now(device_id: int, db: Session = Depends(get_db)):
    """Trigger immediate polling for a device"""
    # This would integrate with the polling service
    # For now, return a success message
    return {"message": f"Polling triggered for device {device_id}"}