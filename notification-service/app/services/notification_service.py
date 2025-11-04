import asyncio
import aiosmtplib
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from datetime import datetime
import logging
from app.config import settings
from app.models import Notification, Alert, NotificationChannel
from app.schemas import NotificationCreate
from app.notifiers.base import BaseNotifier
from app.notifiers.email_notifier import EmailNotifier
from app.notifiers.slack_notifier import SlackNotifier
from app.notifiers.webhook_notifier import WebhookNotifier

logger = logging.getLogger(__name__)

class NotificationService:
    """Service for sending notifications through various channels"""
    
    def __init__(self, db: Session):
        self.db = db
        self.notifiers = {
            "email": EmailNotifier(),
            "slack": SlackNotifier(),
            "webhook": WebhookNotifier()
        }
    
    async def send_notification(self, notification_data: Dict[str, Any]) -> Notification:
        """Send a notification through specified channel"""
        from app.crud import create_notification
        
        # Create notification record
        notification = create_notification(self.db, notification_data)
        
        try:
            # Get notifier for the channel
            notifier = self.notifiers.get(notification_data["channel"])
            if not notifier:
                raise ValueError(f"Unsupported notification channel: {notification_data['channel']}")
            
            # Send notification
            success = await notifier.send(
                recipient=notification_data["recipient"],
                subject=notification_data["subject"],
                message=notification_data["message"]
            )
            
            if success:
                notification.status = "sent"
                notification.sent_at = datetime.utcnow()
                logger.info(f"Notification sent via {notification_data['channel']} to {notification_data['recipient']}")
            else:
                notification.status = "failed"
                notification.error_message = "Failed to send notification"
                logger.error(f"Failed to send notification via {notification_data['channel']}")
            
        except Exception as e:
            notification.status = "failed"
            notification.error_message = str(e)
            logger.error(f"Error sending notification: {str(e)}")
        
        self.db.commit()
        return notification
    
    async def send_alert_notifications(self, alert: Alert) -> List[Notification]:
        """Send notifications for an alert through all enabled channels"""
        notifications = []
        
        # Get alert rule to determine enabled channels
        rule = alert.rule
        if not rule or not rule.is_active:
            return notifications
        
        enabled_channels = rule.enabled_channels or ["email"]
        
        for channel in enabled_channels:
            try:
                # Get channel configuration
                channel_config = self._get_channel_config(channel)
                if not channel_config:
                    logger.warning(f"Channel {channel} not configured for alert {alert.id}")
                    continue
                
                # Create notification data
                notification_data = {
                    "alert_id": alert.id,
                    "channel": channel,
                    "recipient": channel_config.get("recipient"),
                    "subject": self._generate_alert_subject(alert),
                    "message": self._generate_alert_message(alert)
                }
                
                # Send notification
                notification = await self.send_notification(notification_data)
                notifications.append(notification)
                
            except Exception as e:
                logger.error(f"Error sending {channel} notification for alert {alert.id}: {str(e)}")
        
        return notifications
    
    def _get_channel_config(self, channel: str) -> Optional[Dict[str, Any]]:
        """Get configuration for a notification channel"""
        channel_record = self.db.query(NotificationChannel).filter(
            NotificationChannel.name == channel,
            NotificationChannel.is_active == True
        ).first()
        
        return channel_record.config if channel_record else None
    
    def _generate_alert_subject(self, alert: Alert) -> str:
        """Generate alert subject"""
        return f"[{alert.severity.upper()}] {alert.metric_name} Alert - {alert.device_ip}"
    
    def _generate_alert_message(self, alert: Alert) -> str:
        """Generate alert message"""
        message = f"""
        Alert Details:
        - Severity: {alert.severity}
        - Device: {alert.device_ip} (ID: {alert.device_id})
        - Metric: {alert.metric_name}
        - Current Value: {alert.metric_value}
        - Threshold: {alert.threshold_value}
        - Message: {alert.message}
        - Time: {alert.created_at}
        
        Rule: {alert.rule.name if alert.rule else 'N/A'}
        """
        
        if alert.rule and alert.rule.description:
            message += f"\nDescription: {alert.rule.description}"
        
        return message.strip()
    
    async def test_channel(self, channel: str, recipient: str) -> bool:
        """Test notification channel"""
        try:
            notifier = self.notifiers.get(channel)
            if not notifier:
                return False
            
            test_data = {
                "recipient": recipient,
                "subject": "Test Notification",
                "message": "This is a test notification from LAN Monitoring System."
            }
            
            return await notifier.send(**test_data)
            
        except Exception as e:
            logger.error(f"Channel test failed for {channel}: {str(e)}")
            return False
    
    def get_notification_stats(self, hours: int = 24) -> Dict[str, Any]:
        """Get notification statistics"""
        from app.crud import get_notifications_count
        
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        
        # Total notifications
        total_notifications = get_notifications_count(self.db, since=cutoff_time)
        
        # Notifications by status
        sent_notifications = self.db.query(Notification).filter(
            Notification.status == "sent",
            Notification.created_at >= cutoff_time
        ).count()
        
        failed_notifications = self.db.query(Notification).filter(
            Notification.status == "failed",
            Notification.created_at >= cutoff_time
        ).count()
        
        pending_notifications = self.db.query(Notification).filter(
            Notification.status == "pending",
            Notification.created_at >= cutoff_time
        ).count()
        
        # Notifications by channel
        notifications_by_channel = {}
        for channel in ["email", "slack", "webhook"]:
            count = self.db.query(Notification).filter(
                Notification.channel == channel,
                Notification.created_at >= cutoff_time
            ).count()
            notifications_by_channel[channel] = count
        
        return {
            "period_hours": hours,
            "total_notifications": total_notifications,
            "by_status": {
                "sent": sent_notifications,
                "failed": failed_notifications,
                "pending": pending_notifications
            },
            "by_channel": notifications_by_channel,
            "success_rate": round(sent_notifications / total_notifications * 100, 2) if total_notifications > 0 else 0
        }