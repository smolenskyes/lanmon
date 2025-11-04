from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime, timedelta
from app.database import get_db
from app.schemas import DeviceResponse, DeviceStatusResponse
from app.crud import (
    get_devices, 
    get_device, 
    get_device_status_history,
    get_current_device_status
)
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("/", response_model=List[DeviceResponse])
async def list_devices(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Get list of all devices"""
    devices = get_devices(db, skip=skip, limit=limit)
    return devices

@router.get("/{device_id}", response_model=DeviceResponse)
async def get_device_by_id(device_id: int, db: Session = Depends(get_db)):
    """Get device by ID"""
    device = get_device(db, device_id)
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found"
        )
    return device

@router.get("/{device_id}/status")
async def get_device_status(device_id: int, db: Session = Depends(get_db)):
    """Get current device status"""
    # Verify device exists
    device = get_device(db, device_id)
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found"
        )
    
    try:
        status_info = get_current_device_status(db, device_id)
        
        return {
            "device_id": device_id,
            "current_status": status_info,
            "last_seen": device.last_seen,
            "is_online": device.last_seen and (datetime.utcnow() - device.last_seen) < timedelta(minutes=5)
        }
        
    except Exception as e:
        logger.error(f"Error getting device status: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get device status"
        )

@router.get("/{device_id}/status/history", response_model=List[DeviceStatusResponse])
async def get_device_status_history_route(
    device_id: int,
    hours: int = 24,
    db: Session = Depends(get_db)
):
    """Get device status history"""
    # Verify device exists
    device = get_device(db, device_id)
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found"
        )
    
    try:
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=hours)
        
        status_history = get_device_status_history(db, device_id, start_time, end_time)
        
        return status_history
        
    except Exception as e:
        logger.error(f"Error getting device status history: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get status history"
        )