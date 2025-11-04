from abc import ABC, abstractmethod
from typing import Optional
import logging

logger = logging.getLogger(__name__)

class BaseNotifier(ABC):
    """Base class for all notification providers"""
    
    def __init__(self):
        self.is_configured = False
    
    @abstractmethod
    async def send(self, recipient: str, subject: str, message: str) -> bool:
        """Send notification"""
        pass
    
    @abstractmethod
    async def test_connection(self) -> bool:
        """Test connection to notification service"""
        pass
    
    def _validate_configuration(self) -> bool:
        """Validate that notifier is properly configured"""
        if not self.is_configured:
            logger.warning("Notifier is not configured")
            return False
        return True