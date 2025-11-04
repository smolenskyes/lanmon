from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.schemas import DeviceResponse, DeviceCreate, DeviceUpdate, DiscoveryRequest, DiscoveryResponse
from app.models import Device
from app.collectors.device_discovery import DeviceDiscovery
from app.crud import (
    get_devices, 
    get_device, 
    create_device, 
    update_device, 
    delete_device,
    get_device_by_ip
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

@router.post("/", response_model=DeviceResponse)
async def create_new_device(device_data: DeviceCreate, db: Session = Depends(get_db)):
    """Create new device"""
    # Check if device with same IP already exists
    existing_device = get_device_by_ip(db, device_data.ip_address)
    if existing_device:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Device with this IP address already exists"
        )
    
    device = create_device(db, device_data)
    logger.info(f"Created new device: {device.ip_address}")
    
    return device

@router.put("/{device_id}", response_model=DeviceResponse)
async def update_device_by_id(
    device_id: int, 
    device_update: DeviceUpdate, 
    db: Session = Depends(get_db)
):
    """Update device by ID"""
    device = update_device(db, device_id, device_update)
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found"
        )
    
    logger.info(f"Updated device: {device.ip_address}")
    return device

@router.delete("/{device_id}")
async def delete_device_by_id(device_id: int, db: Session = Depends(get_db)):
    """Delete device by ID"""
    success = delete_device(db, device_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found"
        )
    
    logger.info(f"Deleted device ID: {device_id}")
    return {"message": "Device deleted successfully"}

@router.post("/discover", response_model=DiscoveryResponse)
async def discover_devices(discovery_request: DiscoveryRequest, db: Session = Depends(get_db)):
    """Discover devices in network range"""
    try:
        discovery = DeviceDiscovery(discovery_request.snmp_community)
        discovered_devices = await discovery.discover_network(discovery_request.network_range)
        
        # Add discovered devices to database
        added_devices = []
        for device_info in discovered_devices:
            if device_info["reachable"]:
                # Check if device already exists
                existing_device = get_device_by_ip(db, device_info["ip_address"])
                if not existing_device:
                    device_data = DeviceCreate(
                        ip_address=device_info["ip_address"],
                        hostname=device_info.get("sys_name"),
                        device_type=device_info.get("device_type"),
                        vendor=device_info.get("vendor"),
                        snmp_community=discovery_request.snmp_community
                    )
                    device = create_device(db, device_data)
                    added_devices.append(device_info)
        
        logger.info(f"Discovery completed: {len(discovered_devices)} found, {len(added_devices)} added")
        
        return DiscoveryResponse(
            discovered_devices=discovered_devices,
            total_found=len(discovered_devices)
        )
        
    except Exception as e:
        logger.error(f"Device discovery failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Discovery failed: {str(e)}"
        )