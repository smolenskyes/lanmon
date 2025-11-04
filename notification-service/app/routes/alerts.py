from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta
from app.database import get_db
from app.schemas import AlertResponse, AlertUpdate, AlertCreate
from app.services.alert_service import AlertService
from app.crud import get_alert, get_alerts
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("/", response_model=List[AlertResponse])
async def list_alerts(
    skip: int = 0,
    limit: int = 100,
    device_id: Optional[int] = None,
    severity: Optional[str] = None,
    acknowledged: Optional[bool] = None,
    hours: Optional[int] = 24,
    db: Session = Depends(get_db)
):
    """Get list of alerts with filtering"""
    try:
        alerts = get_alerts(
            db, 
            skip=skip, 
            limit=limit, 
            device_id=device_id,
            severity=severity,
            acknowledged=acknowledged,
            hours=hours
        )
        return alerts
    except Exception as e:
        logger.error(f"Error listing alerts: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve alerts"
        )

@router.get("/active", response_model=List[AlertResponse])
async def get_active_alerts(
    device_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """Get active (unresolved) alerts"""
    try:
        alert_service = AlertService(db)
        alerts = alert_service.get_active_alerts(device_id)
        return alerts
    except Exception as e:
        logger.error(f"Error getting active alerts: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve active alerts"
        )

@router.get("/{alert_id}", response_model=AlertResponse)
async def get_alert_by_id(alert_id: int, db: Session = Depends(get_db)):
    """Get alert by ID"""
    alert = get_alert(db, alert_id)
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert not found"
        )
    return alert

@router.post("/", response_model=AlertResponse)
async def create_alert(alert_data: AlertCreate, db: Session = Depends(get_db)):
    """Create a new alert"""
    try:
        from app.crud import create_alert
        
        alert = create_alert(db, alert_data.dict())
        logger.info(f"Created alert: {alert.id}")
        
        return alert
        
    except Exception as e:
        logger.error(f"Error creating alert: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create alert"
        )

@router.put("/{alert_id}", response_model=AlertResponse)
async def update_alert(
    alert_id: int, 
    alert_update: AlertUpdate, 
    db: Session = Depends(get_db)
):
    """Update alert (acknowledge, etc.)"""
    try:
        from app.crud import update_alert
        
        alert = update_alert(db, alert_id, alert_update.dict(exclude_unset=True))
        if not alert:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Alert not found"
            )
        
        logger.info(f"Updated alert: {alert_id}")
        return alert
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating alert: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update alert"
        )

@router.post("/{alert_id}/acknowledge")
async def acknowledge_alert(
    alert_id: int,
    acknowledged_by: str = "system",
    db: Session = Depends(get_db)
):
    """Acknowledge an alert"""
    try:
        alert_service = AlertService(db)
        alert = alert_service.acknowledge_alert(alert_id, acknowledged_by)
        
        if not alert:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Alert not found"
            )
        
        return {"message": f"Alert {alert_id} acknowledged by {acknowledged_by}"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error acknowledging alert: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to acknowledge alert"
        )

@router.post("/{alert_id}/resolve")
async def resolve_alert(alert_id: int, db: Session = Depends(get_db)):
    """Resolve an alert"""
    try:
        alert_service = AlertService(db)
        alert = alert_service.resolve_alert(alert_id)
        
        if not alert:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Alert not found"
            )
        
        return {"message": f"Alert {alert_id} resolved"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error resolving alert: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to resolve alert"
        )

@router.get("/stats/summary")
async def get_alert_stats(hours: int = 24, db: Session = Depends(get_db)):
    """Get alert statistics"""
    try:
        alert_service = AlertService(db)
        stats = alert_service.get_alert_stats(hours)
        return stats
        
    except Exception as e:
        logger.error(f"Error getting alert stats: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get alert statistics"
        )

@router.delete("/{alert_id}")
async def delete_alert(alert_id: int, db: Session = Depends(get_db)):
    """Delete an alert"""
    try:
        from app.crud import delete_alert
        
        success = delete_alert(db, alert_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Alert not found"
            )
        
        logger.info(f"Deleted alert: {alert_id}")
        return {"message": "Alert deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting alert: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete alert"
        )