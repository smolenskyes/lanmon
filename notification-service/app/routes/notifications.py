from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta
from app.database import get_db
from app.schemas import NotificationResponse, NotificationCreate, NotificationChannelResponse, NotificationChannelCreate
from app.services.notification_service import NotificationService
from app.crud import get_notifications, get_notification_channels, create_notification_channel
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("/", response_model=List[NotificationResponse])
async def list_notifications(
    skip: int = 0,
    limit: int = 100,
    channel: Optional[str] = None,
    status: Optional[str] = None,
    hours: Optional[int] = 24,
    db: Session = Depends(get_db)
):
    """Get list of notifications"""
    try:
        notifications = get_notifications(
            db, 
            skip=skip, 
            limit=limit, 
            channel=channel,
            status=status,
            hours=hours
        )
        return notifications
    except Exception as e:
        logger.error(f"Error listing notifications: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve notifications"
        )

@router.get("/stats/summary")
async def get_notification_stats(hours: int = 24, db: Session = Depends(get_db)):
    """Get notification statistics"""
    try:
        notification_service = NotificationService(db)
        stats = notification_service.get_notification_stats(hours)
        return stats
        
    except Exception as e:
        logger.error(f"Error getting notification stats: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get notification statistics"
        )

@router.post("/test")
async def test_notification(
    channel: str,
    recipient: str,
    db: Session = Depends(get_db)
):
    """Test notification channel"""
    try:
        notification_service = NotificationService(db)
        success = await notification_service.test_channel(channel, recipient)
        
        if success:
            return {"message": f"Test notification sent via {channel} to {recipient}"}
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to send test notification via {channel}"
            )
            
    except Exception as e:
        logger.error(f"Error testing notification channel: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Test failed: {str(e)}"
        )

@router.get("/channels", response_model=List[NotificationChannelResponse])
async def list_notification_channels(db: Session = Depends(get_db)):
    """Get list of notification channels"""
    try:
        channels = get_notification_channels(db)
        return channels
    except Exception as e:
        logger.error(f"Error listing notification channels: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve notification channels"
        )

@router.post("/channels", response_model=NotificationChannelResponse)
async def create_notification_channel_route(
    channel_data: NotificationChannelCreate,
    db: Session = Depends(get_db)
):
    """Create a new notification channel"""
    try:
        channel = create_notification_channel(db, channel_data.dict())
        logger.info(f"Created notification channel: {channel.name}")
        
        return channel
        
    except Exception as e:
        logger.error(f"Error creating notification channel: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create notification channel"
        )

@router.put("/channels/{channel_id}")
async def update_notification_channel(
    channel_id: int,
    channel_update: dict,
    db: Session = Depends(get_db)
):
    """Update notification channel"""
    try:
        from app.crud import update_notification_channel
        
        channel = update_notification_channel(db, channel_id, channel_update)
        if not channel:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Notification channel not found"
            )
        
        logger.info(f"Updated notification channel: {channel_id}")
        return {"message": "Notification channel updated successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating notification channel: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update notification channel"
        )

@router.delete("/channels/{channel_id}")
async def delete_notification_channel(channel_id: int, db: Session = Depends(get_db)):
    """Delete notification channel"""
    try:
        from app.crud import delete_notification_channel
        
        success = delete_notification_channel(db, channel_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Notification channel not found"
            )
        
        logger.info(f"Deleted notification channel: {channel_id}")
        return {"message": "Notification channel deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting notification channel: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete notification channel"
        )