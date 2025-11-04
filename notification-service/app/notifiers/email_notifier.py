import aiosmtplib
from typing import Optional
import logging
from app.config import settings
from .base import BaseNotifier

logger = logging.getLogger(__name__)

class EmailNotifier(BaseNotifier):
    """Email notification provider"""
    
    def __init__(self):
        super().__init__()
        self.is_configured = self._check_configuration()
    
    def _check_configuration(self) -> bool:
        """Check if email configuration is complete"""
        required_config = [
            settings.SMTP_SERVER,
            settings.SMTP_PORT,
            settings.SMTP_USERNAME,
            settings.SMTP_PASSWORD
        ]
        return all(required_config)
    
    async def send(self, recipient: str, subject: str, message: str) -> bool:
        """Send email notification"""
        if not self._validate_configuration():
            return False
        
        try:
            # Create email message
            email_message = f"""From: LAN Monitoring System <{settings.SMTP_USERNAME}>
To: {recipient}
Subject: {subject}

{message}

---
This is an automated message from LAN Monitoring System.
"""
            
            # Connect to SMTP server
            smtp = aiosmtplib.SMTP(
                hostname=settings.SMTP_SERVER,
                port=settings.SMTP_PORT,
                use_tls=settings.SMTP_USE_TLS
            )
            
            await smtp.connect()
            
            if settings.SMTP_USE_TLS:
                await smtp.starttls()
            
            await smtp.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            
            # Send email
            await smtp.sendmail(
                settings.SMTP_USERNAME,
                recipient,
                email_message
            )
            
            await smtp.quit()
            
            logger.info(f"Email sent to {recipient}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email to {recipient}: {str(e)}")
            return False
    
    async def test_connection(self) -> bool:
        """Test SMTP connection"""
        if not self._check_configuration():
            return False
        
        try:
            smtp = aiosmtplib.SMTP(
                hostname=settings.SMTP_SERVER,
                port=settings.SMTP_PORT,
                use_tls=settings.SMTP_USE_TLS
            )
            
            await smtp.connect()
            
            if settings.SMTP_USE_TLS:
                await smtp.starttls()
            
            await smtp.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            await smtp.quit()
            
            logger.info("SMTP connection test successful")
            return True
            
        except Exception as e:
            logger.error(f"SMTP connection test failed: {str(e)}")
            return False